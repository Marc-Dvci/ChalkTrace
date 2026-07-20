from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import typer

from chalktrace.config import get_settings

app = typer.Typer(
    help="ChalkTrace turns course evidence into verified adaptive learning.",
    no_args_is_help=True,
)


def _serve(reload: bool) -> None:
    settings = get_settings()
    web_dist = Path(__file__).resolve().parent.parent / "apps" / "web" / "dist"
    if not web_dist.exists():
        typer.echo("Web build missing; building it now...")
        npm = shutil.which("npm") or shutil.which("npm.cmd")
        if npm is None:
            raise typer.BadParameter("npm is required to build the web application")
        subprocess.run([npm, "--prefix", "apps/web", "run", "build"], check=True)
    import uvicorn

    uvicorn.run(
        "chalktrace.api.app:app",
        host=settings.host,
        port=settings.port,
        reload=reload,
    )


@app.command()
def serve(reload: bool = typer.Option(False, help="Reload the API after source changes.")) -> None:
    """Start the ChalkTrace application."""
    _serve(reload)


@app.command(hidden=True)
def demo(reload: bool = typer.Option(False, help="Reload the API after source changes.")) -> None:
    """Start the ChalkTrace application."""
    _serve(reload)


@app.command()
def doctor() -> None:
    """Report safe local configuration without printing credentials."""
    settings = get_settings()
    typer.echo(f"ChalkTrace environment: {settings.environment}")
    typer.echo(f"Hosted address: http://{settings.host}:{settings.port}")
    typer.echo(f"Live GPT-5.6 configured: {bool(settings.openai_api_key)}")
    typer.echo(f"Live build route enabled: {settings.live_build_enabled}")
    typer.echo(f"Architect model: {settings.openai_architect_model}")


@app.command()
def ingest(
    document: Path = typer.Argument(..., exists=True, dir_okay=False, readable=True),
    title: str | None = typer.Option(None, help="Document title; defaults to the file name."),
    objective: str | None = typer.Option(None, help="Learning objective for the candidate skeleton."),
    cite: list[str] = typer.Option([], help="Span IDs the candidate must cite (repeatable)."),
    out: Path = typer.Option(
        Path(".chalktrace/ingest"), help="Directory that receives the quarantined bundle."
    ),
    propose: bool = typer.Option(
        False, help="Also ask the live GPT-5.6 course architect for a quarantined lesson proposal."
    ),
    print_prompt: bool = typer.Option(
        False,
        "--print-prompt",
        help="Print the exact course-architect prompt to paste into the ChatGPT app (no API key needed).",
    ),
    capture_answer: Path | None = typer.Option(
        None,
        "--capture-answer",
        exists=True,
        dir_okay=False,
        readable=True,
        help="Capture a real model answer saved from the ChatGPT app; validated like the live path.",
    ),
    capture_model: str = typer.Option(
        "gpt-5.6-sol", help="The model that produced the answer given to --capture-answer."
    ),
) -> None:
    """Turn a supported course file into content-addressed, quarantined source regions.

    The document is treated as untrusted data. Nothing in it is executed or followed,
    and the resulting candidate cannot publish: publication always requires the full
    course policy and an authorized educator review.
    """

    from chalktrace.ingest import extract_course_upload, ingest_course_document, write_bundle

    extracted = extract_course_upload(document.name, document.read_bytes())
    text = "\n\n".join(f"# {part.title}\n\n{part.text}" for part in extracted)
    document_title = title or document.stem.replace("-", " ").replace("_", " ").strip()
    kwargs: dict[str, object] = {"document_title": document_title}
    if objective is not None:
        kwargs["objective"] = objective
    if cite:
        kwargs["cited_span_ids"] = tuple(cite)
    bundle = ingest_course_document(text, **kwargs)  # type: ignore[arg-type]

    typer.echo(f"Document: {document_title}")
    typer.echo(f"Document hash: {bundle.document_hash}")
    typer.echo(f"Spans: {len(bundle.spans)} content-addressed region(s)")
    for span in bundle.spans:
        typer.echo(f"  {span.span_id}  {span.content_hash[:26]}…  {span.locator[:60]}")
    typer.echo(f"Candidate hash: {bundle.candidate_hash}")
    for check in bundle.checks:
        typer.echo(f"  check {check.name}: {check.status.value} ({check.code})")
    typer.echo(
        f"Verdict: {bundle.verdict} — publication requires the full course policy and educator review"
    )
    target = write_bundle(bundle, out)
    typer.echo(f"Bundle: {target}")

    if print_prompt:
        from chalktrace.generation.manual_capture import build_manual_prompt

        typer.echo("")
        typer.echo(build_manual_prompt(bundle.spans))
        return

    if capture_answer is not None:
        from chalktrace.generation.manual_capture import (
            capture_manual_proposal,
            write_manual_proposal_trace,
        )
        from chalktrace.generation.openai_gateway import OpenAIGatewayError

        try:
            captured = capture_manual_proposal(
                capture_answer.read_text(encoding="utf-8"),
                bundle.spans,
                model=capture_model,
            )
        except OpenAIGatewayError as error:
            typer.echo(f"Manual capture rejected ({error.code}): {error}")
            raise typer.Exit(code=1) from error
        typer.echo(f"Captured proposal ({captured.model}, ChatGPT app): {captured.candidate.title}")
        typer.echo(
            f"  provenance: {captured.provenance} — human-attested paste, no provider response id"
        )
        typer.echo(f"  cited spans: {', '.join(captured.candidate.source_span_ids)}")
        typer.echo(f"  candidate hash: {captured.candidate_hash}")
        typer.echo(
            f"  status: {captured.publication_status} — never publishable without full verification"
        )
        typer.echo(f"  trace: {write_manual_proposal_trace(captured, out)}")
        return

    if propose:
        import asyncio

        from chalktrace.generation.openai_gateway import (
            OpenAIGateway,
            OpenAIGatewayError,
            write_proposal_trace,
        )

        settings = get_settings()
        try:
            gateway = OpenAIGateway(settings)
            trace = asyncio.run(gateway.propose_lesson(bundle.spans))
        except (OpenAIGatewayError, ValueError) as error:
            typer.echo(f"Live proposal unavailable: {error}")
            raise typer.Exit(code=1) from error
        typer.echo(f"Live proposal ({trace.model}): {trace.candidate.title}")
        typer.echo(f"  provider response: {trace.provider_response_id}")
        typer.echo(f"  candidate hash: {trace.candidate_hash}")
        typer.echo(f"  status: {trace.publication_status} — never publishable without full verification")
        trace_path = write_proposal_trace(trace, out)
        typer.echo(f"  trace: {trace_path}")
