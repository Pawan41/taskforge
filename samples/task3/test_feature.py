import pytest
import click
from click.testing import CliRunner


def test_option_mutually_exclusive_attribute():
    opt_default = click.Option(["--foo"])
    assert opt_default.mutually_exclusive == ()

    opt_with_list = click.Option(["--foo"], mutually_exclusive=["bar", "baz"])
    assert opt_with_list.mutually_exclusive == ("bar", "baz")


def test_mutually_exclusive_cli_error():
    @click.command()
    @click.option("--foo", mutually_exclusive=["bar"])
    @click.option("--bar")
    def cli(foo, bar):
        click.echo(f"foo={foo}, bar={bar}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--foo", "1", "--bar", "2"])
    assert result.exit_code == 2
    assert "Option '--bar' is mutually exclusive with '--foo'." in result.output


def test_mutually_exclusive_reverse_order():
    @click.command()
    @click.option("--foo", mutually_exclusive=["bar"])
    @click.option("--bar")
    def cli(foo, bar):
        click.echo(f"foo={foo}, bar={bar}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--bar", "2", "--foo", "1"])
    assert result.exit_code == 2
    assert "Option '--foo' is mutually exclusive with '--bar'." in result.output


def test_mutually_exclusive_single_option_success():
    @click.command()
    @click.option("--foo", mutually_exclusive=["bar"])
    @click.option("--bar")
    def cli(foo, bar):
        click.echo(f"foo={foo}, bar={bar}")

    runner = CliRunner()
    res1 = runner.invoke(cli, ["--foo", "hello"])
    assert res1.exit_code == 0
    assert res1.output == "foo=hello, bar=None\n"

    res2 = runner.invoke(cli, ["--bar", "world"])
    assert res2.exit_code == 0
    assert res2.output == "foo=None, bar=world\n"

    res3 = runner.invoke(cli, [])
    assert res3.exit_code == 0
    assert res3.output == "foo=None, bar=None\n"


def test_mutually_exclusive_with_defaults():
    @click.command()
    @click.option("--foo", default="default_foo", mutually_exclusive=["bar"])
    @click.option("--bar", default="default_bar")
    def cli(foo, bar):
        click.echo(f"foo={foo}, bar={bar}")

    runner = CliRunner()
    res = runner.invoke(cli, ["--foo", "custom_foo"])
    assert res.exit_code == 0
    assert res.output == "foo=custom_foo, bar=default_bar\n"

    res2 = runner.invoke(cli, ["--bar", "custom_bar"])
    assert res2.exit_code == 0
    assert res2.output == "foo=default_foo, bar=custom_bar\n"


def test_mutually_exclusive_exception_attributes():
    @click.command()
    @click.option("--foo", mutually_exclusive=["bar"])
    @click.option("--bar")
    def cli(foo, bar):
        pass

    with pytest.raises(click.BadOptionUsage) as exc_info:
        cli.main(["--foo", "1", "--bar", "2"], standalone_mode=False)

    assert exc_info.value.option_name == "--bar"
    assert exc_info.value.message == "Option '--bar' is mutually exclusive with '--foo'."


def test_mutually_exclusive_boolean_flags():
    @click.command()
    @click.option("--enable", is_flag=True, mutually_exclusive=["disable"])
    @click.option("--disable", is_flag=True)
    def cli(enable, disable):
        click.echo(f"enable={enable}, disable={disable}")

    runner = CliRunner()
    res_both = runner.invoke(cli, ["--enable", "--disable"])
    assert res_both.exit_code == 2
    assert "Option '--disable' is mutually exclusive with '--enable'." in res_both.output

    res_single = runner.invoke(cli, ["--enable"])
    assert res_single.exit_code == 0
    assert res_single.output == "enable=True, disable=False\n"


def test_mutually_exclusive_envvar():
    @click.command()
    @click.option("--foo", envvar="APP_FOO", mutually_exclusive=["bar"])
    @click.option("--bar")
    def cli(foo, bar):
        pass

    runner = CliRunner()
    res = runner.invoke(cli, ["--bar", "val"], env={"APP_FOO": "env_val"})
    assert res.exit_code == 2
    assert "Option '--foo' is mutually exclusive with '--bar'." in res.output


def test_mutually_exclusive_multiple_candidates():
    @click.command()
    @click.option("--foo", mutually_exclusive=["bar", "baz"])
    @click.option("--bar")
    @click.option("--baz")
    def cli(foo, bar, baz):
        pass

    runner = CliRunner()
    res = runner.invoke(cli, ["--foo", "1", "--baz", "2"])
    assert res.exit_code == 2
    assert "Option '--baz' is mutually exclusive with '--foo'." in res.output
