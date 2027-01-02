Add support for mutually exclusive command options in Click.

### Requirements:
1. Update `Option.__init__` to accept a `mutually_exclusive` parameter:
   - `mutually_exclusive: str | cabc.Sequence[str] | None = None`
   - Store this on the `Option` instance as `self.mutually_exclusive: tuple[str, ...]`.
   - If `mutually_exclusive` is `None`, `self.mutually_exclusive` must be `()`.
   - If `mutually_exclusive` is a `str`, `self.mutually_exclusive` must be `(mutually_exclusive,)`.
   - If `mutually_exclusive` is a sequence of strings, `self.mutually_exclusive` must be `tuple(mutually_exclusive)`.

2. Validation in `Command.parse_args`:
   - After parameters are parsed and parameter sources are recorded in `ctx`, inspect all `Option` parameters on the command.
   - For any option `param` where `ctx.get_parameter_source(param.name)` is not `None` and not `ParameterSource.DEFAULT`:
     - For each `target_name` in `param.mutually_exclusive`:
       - Check if `ctx.get_parameter_source(target_name)` is not `None` and not `ParameterSource.DEFAULT`.
       - If both options have non-default parameter sources and `not ctx.resilient_parsing`:
         - Raise `BadOptionUsage(opt_str, f"Option {opt_str!r} is mutually exclusive with {target_str!r}.", ctx=ctx)`.
         - `opt_str`: `param.opts[0]` if `param.opts` is non-empty, else `param.name`.
         - `target_str`: `target_param.opts[0]` if a parameter with name `target_name` exists on the command and has non-empty `opts`, otherwise `target_name`.