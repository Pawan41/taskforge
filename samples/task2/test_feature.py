import pytest
import click
from click.testing import CliRunner


def test_mutually_exclusive_attribute_init():
    opt_none = click.Option(["--foo"])
    assert opt_none.mutually_exclusive == ()

    opt_str = click.Option(["--foo"], mutually_exclusive="bar")
    assert opt_str.mutually_exclusive == ("bar",)

    opt_seq = click.Option(["--foo"], mutually_exclusive=["bar", "baz"])
    assert opt_seq.mutually_exclusive == ("bar", "baz")


def test_mutually_exclusive_options_pass_single():
    @click.command()
    @click.option("--foo", mutually_exclusive="bar")
    @click.option("--bar")
    def cli(foo, bar):
        click.echo(f"foo={foo}, bar={bar}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--foo", "hello"])
    assert result.exit_code == 0
    assert "foo=hello, bar=None" in result.output

    result = runner.invoke(cli, ["--bar", "world"])
    assert result.exit_code == 0
    assert "foo=None, bar=world" in result.output


def test_mutually_exclusive_options_conflict():
    @click.command()
    @click.option("--foo", mutually_exclusive="bar")
    @click.option("--bar")
    def cli(foo, bar):
        click.echo(f"foo={foo}, bar={bar}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--foo", "hello", "--bar", "world"])
    assert result.exit_code != 0
    assert "Error: Option '--foo' is mutually exclusive with '--bar'." in result.output


def test_mutually_exclusive_sequence_conflict():
    @click.command()
    @click.option("--output", mutually_exclusive=["json_out", "csv_out"])
    @click.option("--json-out", "json_out", is_flag=True)
    @click.option("--csv-out", "csv_out", is_flag=True)
    def cli(output, json_out, csv_out):
        pass

    runner = CliRunner()
    result = runner.invoke(cli, ["--output", "file.txt", "--csv-out"])
    assert result.exit_code != 0
    assert "Option '--output' is mutually exclusive with '--csv-out'." in result.output


def test_mutually_exclusive_resilient_parsing():
    @click.command()
    @click.option("--foo", mutually_exclusive="bar")
    @click.option("--bar")
    def cli(foo, bar):
        pass

    ctx = cli.make_context("cli", ["--foo", "1", "--bar", "2"], resilient_parsing=True)
    cli.parse_args(ctx, ["--foo", "1", "--bar", "2"])
    assert ctx.params["foo"] == "1"
    assert ctx.params["bar"] == "2"
