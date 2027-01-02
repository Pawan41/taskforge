import pytest
import click
from click.testing import CliRunner


def test_mutually_exclusive_attribute():
    opt_default = click.Option(["--foo"])
    assert opt_default.mutually_exclusive == ()

    opt_explicit = click.Option(["--foo"], mutually_exclusive=["bar", "baz"])
    assert opt_explicit.mutually_exclusive == ("bar", "baz")


def test_mutually_exclusive_decorator():
    @click.command()
    @click.option("--alpha", mutually_exclusive=["beta"])
    @click.option("--beta")
    def cli(alpha, beta):
        pass

    alpha_param = cli.params[0]
    assert isinstance(alpha_param, click.Option)
    assert alpha_param.mutually_exclusive == ("beta",)


def test_mutually_exclusive_single_option_success():
    @click.command()
    @click.option("--alpha", mutually_exclusive=["beta"])
    @click.option("--beta")
    def cli(alpha, beta):
        click.echo(f"alpha={alpha}, beta={beta}")

    runner = CliRunner()
    res1 = runner.invoke(cli, ["--alpha", "1"])
    assert res1.exit_code == 0
    assert "alpha=1, beta=None" in res1.output

    res2 = runner.invoke(cli, ["--beta", "2"])
    assert res2.exit_code == 0
    assert "alpha=None, beta=2" in res2.output

    res3 = runner.invoke(cli, [])
    assert res3.exit_code == 0
    assert "alpha=None, beta=None" in res3.output


def test_mutually_exclusive_conflict_raises_bad_option_usage():
    @click.command()
    @click.option("--alpha", mutually_exclusive=["beta"])
    @click.option("--beta")
    def cli(alpha, beta):
        pass

    runner = CliRunner()
    res = runner.invoke(cli, ["--alpha", "1", "--beta", "2"])
    assert res.exit_code == 2
    assert "Error: Option '--alpha' is mutually exclusive with '--beta'." in res.output

    with pytest.raises(click.BadOptionUsage) as exc_info:
        cli(["--alpha", "1", "--beta", "2"], standalone_mode=False)

    assert exc_info.value.option_name == "--alpha"
    assert exc_info.value.message == "Option '--alpha' is mutually exclusive with '--beta'."


def test_mutually_exclusive_with_default_value_ignored():
    @click.command()
    @click.option("--alpha", mutually_exclusive=["beta"])
    @click.option("--beta", default="default_val")
    def cli(alpha, beta):
        click.echo(f"alpha={alpha}, beta={beta}")

    runner = CliRunner()
    res = runner.invoke(cli, ["--alpha", "foo"])
    assert res.exit_code == 0
    assert "alpha=foo, beta=default_val" in res.output


def test_mutually_exclusive_with_envvar_source():
    @click.command()
    @click.option("--alpha", mutually_exclusive=["beta"])
    @click.option("--beta", envvar="TEST_BETA")
    def cli(alpha, beta):
        pass

    runner = CliRunner()
    res = runner.invoke(cli, ["--alpha", "foo"], env={"TEST_BETA": "bar"})
    assert res.exit_code == 2
    assert "Error: Option '--alpha' is mutually exclusive with '--beta'." in res.output


def test_mutually_exclusive_multiple_candidates():
    @click.command()
    @click.option("--output", mutually_exclusive=["json_fmt", "xml_fmt"])
    @click.option("--json-fmt", is_flag=True)
    @click.option("--xml-fmt", is_flag=True)
    def cli(output, json_fmt, xml_fmt):
        pass

    runner = CliRunner()
    res = runner.invoke(cli, ["--output", "out.txt", "--xml-fmt"])
    assert res.exit_code == 2
    assert "Error: Option '--output' is mutually exclusive with '--xml-fmt'." in res.output


def test_mutually_exclusive_resilient_parsing():
    @click.command()
    @click.option("--alpha", mutually_exclusive=["beta"])
    @click.option("--beta")
    def cli(alpha, beta):
        pass

    ctx = click.Context(cli, resilient_parsing=True)
    cli.parse_args(ctx, ["--alpha", "1", "--beta", "2"])
    assert ctx.params["alpha"] == "1"
    assert ctx.params["beta"] == "2"
