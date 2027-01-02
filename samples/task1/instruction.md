# Mutually exclusive options via `mutually_exclusive` parameter on `Option`

Add support for mutually exclusive options in Click using a `mutually_exclusive` parameter on `Option`.

### Parameter Specification

- Update `Option.__init__` to accept:
  - `mutually_exclusive: cabc.Iterable[str] | None = None`: An iterable of parameter names (strings) that cannot be used together with this option. Stored on the instance as `self.mutually_exclusive: tuple[str, ...]`. When omitted or `None`, it defaults to `()`.
- The `@click.option` decorator must accept `mutually_exclusive` via its keyword attributes and forward it to `Option`.

### Validation & Error Behavior

In `Command.parse_args`, when `ctx.resilient_parsing` is `False`, mutual exclusivity must be validated after all parameters have been processed:

1. For each parameter in `self.get_params(ctx)` that is an instance of `Option` and has a non-empty `mutually_exclusive` tuple:
   - Check whether the option was provided: its parameter source via `ctx.get_parameter_source(param.name)` is neither `None` nor `click.core.ParameterSource.DEFAULT`.
   - If provided, iterate through each `other_name` in `param.mutually_exclusive` (skipping if `other_name == param.name`):
     - Check whether the target parameter was also provided: its parameter source via `ctx.get_parameter_source(other_name)` is neither `None` nor `click.core.ParameterSource.DEFAULT`.
     - If both are provided, raise `click.exceptions.BadOptionUsage`:
       - `option_name`: `param.opts[0]` if `param.opts` is non-empty, otherwise `param.name or ""`.
       - `message`: `f"Option {param_display!r} is mutually exclusive with {other_display!r}."` where `param_display` is `option_name`, and `other_display` is `other_param.opts[0]` if the matching parameter object is found in `self.get_params(ctx)` and has non-empty `opts`, else `other_param.name or ""` if found, else `other_name`.
       - `ctx`: the current `Context`.
2. When `ctx.resilient_parsing` is `True`, validation must not be performed and no exception should be raised.