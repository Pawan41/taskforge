Add support for mutually exclusive options to `click.Option` and `@click.option`.

### Requirements

1. **`Option.__init__` and `@click.option` parameter**:
   - Add a parameter `mutually_exclusive: cabc.Sequence[str] | None = None` to `Option.__init__`.
   - Store this on the `Option` instance as `self.mutually_exclusive: tuple[str, ...]`. When `mutually_exclusive` is `None`, initialize `self.mutually_exclusive` to `()`. When a sequence is passed, convert it to a tuple of strings.
   - `@click.option` must accept `mutually_exclusive` and forward it to `Option`.
   - Each string in `mutually_exclusive` is the parameter name (`param.name`, e.g., `'bar'` for an option declared as `--bar`) of another option on the command.

2. **Bidirectional Enforcement**:
   - Mutual exclusivity is symmetric: if option A declares option B in its `mutually_exclusive` list, then option B is also mutually exclusive with option A, regardless of whether option B explicitly declared A in its `mutually_exclusive` list.

3. **Validation During Parsing**:
   - In `Command.parse_args`, validate mutually exclusive options among the command's parameters.
   - A parameter is considered provided if its parameter source is not `ParameterSource.DEFAULT` and not `None` (for example, provided via `ParameterSource.COMMANDLINE` or `ParameterSource.ENVIRONMENT`). Default values must not trigger a mutual exclusivity conflict when the user did not provide the option.
   - When an option is provided and another option mutually exclusive with it has already been provided, raise a `click.BadOptionUsage` exception with:
     - `option_name`: The primary CLI flag of the currently processed option (`param.opts[0]` if `param.opts` is non-empty, otherwise `param.name`).
     - `ctx`: The current `Context`.
     - `message`: Exactly formatted as:
       `"Option '{option}' is mutually exclusive with '{other_option}'."`
       where `{option}` is the primary CLI flag of the currently processed option (`param.opts[0]` if `param.opts` is non-empty, otherwise `param.name`), and `{other_option}` is the primary CLI flag of the already-provided mutually exclusive option (`other.opts[0]` if `other.opts` is non-empty, otherwise `other.name`).
       For example, if `--bar` is passed after `--foo`, the message is `"Option '--bar' is mutually exclusive with '--foo'."`. If `--foo` is passed after `--bar`, the message is `"Option '--foo' is mutually exclusive with '--bar'."`.
   - Skip mutual exclusivity validation when `ctx.resilient_parsing` is `True`.