"""Command-line interface: `canvals run|score|report|leaderboard|brief|items ...`."""

from __future__ import annotations

from pathlib import Path

import typer

from . import runner
from .items import validation_report

app = typer.Typer(no_args_is_help=True, help="Evaluate LLMs against Canadian survey value distributions.")
items_app = typer.Typer(no_args_is_help=True, help="Inspect and validate the item bank.")
app.add_typer(items_app, name="items")


@app.command()
def run(config: Path = typer.Argument(..., exists=True, help="Run config YAML")):
    """Query every model on every item/condition and score the results."""
    out = runner.run(config)
    typer.echo(f"Results in {out}. Next: canvals report {out}")


@app.command()
def score(run_dir: Path = typer.Argument(..., exists=True), seed: int = 0):
    """Recompute scores for an existing run (no model calls)."""
    runner.rescore(run_dir, seed=seed)


@app.command()
def report(run_dir: Path = typer.Argument(..., exists=True)):
    """Write report.md and figures for a scored run."""
    from .report import write_report

    path = write_report(run_dir)
    typer.echo(f"Report: {path}")


@app.command()
def probe(
    config: Path = typer.Argument(..., exists=True, help="Run config YAML"),
    list_models: bool = typer.Option(False, "--list", help="List models each endpoint serves"),
):
    """Check each configured model answers a survey prompt, and whether logprob mode works."""
    from .probe import probe_models

    probe_models(config, list_models=list_models, echo=typer.echo)


@items_app.command("validate")
def items_validate(paths: list[Path] = typer.Argument(..., exists=True)):
    """Check schema, distributions and gap-class balance."""
    text, ok = validation_report(paths)
    typer.echo(text)
    raise typer.Exit(0 if ok else 1)


@app.command()
def brief(
    config: Path = typer.Argument(..., exists=True, help="Brief config, e.g. configs/brief.yaml"),
    lang: str = typer.Option("both", help="en, fr or both"),
):
    """Write the executive brief as PDF (Canadian English and Quebec French)."""
    from .brief import LANGS, write_brief

    langs = LANGS if lang == "both" else (lang,)
    for path in write_brief(config, langs):
        typer.echo(f"Brief: {path}")


@app.command()
def leaderboard(config: Path = typer.Argument(..., exists=True, help="Leaderboard config, e.g. configs/leaderboard.yaml")):
    """Rank models on the Canadian Values Index, with paired bootstrap intervals."""
    from .leaderboard import write_leaderboard

    typer.echo(f"Leaderboard: {write_leaderboard(config)}")


@items_app.command("from-microdata")
def items_from_microdata(
    spec: Path = typer.Argument(..., exists=True, help="Spec YAML, e.g. sources/gss2020.yaml"),
    data: Path = typer.Argument(..., exists=True, help="Microdata file (csv, dta, sas7bdat, sav)"),
    out: Path = typer.Option(..., "--out", help="Item file to write, e.g. items/gss2020.yaml"),
):
    """Build an item file with weighted distributions from respondent-level microdata."""
    from .microdata import build_items

    typer.echo(build_items(spec, data, out))


@items_app.command("convert-fixed")
def items_convert_fixed(
    sps: Path = typer.Argument(..., exists=True, help="SPSS syntax with the DATA LIST column layout"),
    data: Path = typer.Argument(..., exists=True, help="Fixed-width data file"),
    out: Path = typer.Option(..., "--out", help="Stata file to write, e.g. data/raw/gss2013/gss2013.dta"),
):
    """Convert a fixed-width public-use microdata file to Stata, for from-microdata."""
    from .microdata import convert_fixed_width

    typer.echo(convert_fixed_width(sps, data, out))


@items_app.command("add-subgroups")
def items_add_subgroups(
    spec: Path = typer.Argument(..., exists=True, help="Spec YAML with a subgroups block"),
    data: Path = typer.Argument(..., exists=True, help="Microdata file"),
    items: Path = typer.Argument(..., exists=True, help="Existing item file to add them to"),
):
    """Add subgroup populations (e.g. QC_FR) from microdata to an existing item file."""
    from .microdata import add_subgroups

    typer.echo(add_subgroups(spec, data, items))


@items_app.command("inspect")
def items_inspect(
    data: Path = typer.Argument(..., exists=True, help="Microdata file"),
    pattern: str = typer.Argument(None, help="Case-insensitive column-name filter"),
    values: bool = typer.Option(True, help="Show each column's codes and counts"),
):
    """List microdata columns and their codes (to map spec items to variables)."""
    from .microdata import inspect

    typer.echo(inspect(data, pattern, values))


if __name__ == "__main__":
    app()
