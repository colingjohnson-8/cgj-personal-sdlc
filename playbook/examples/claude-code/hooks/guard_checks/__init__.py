"""Checks used by block-destructive.py. Each module is independent and exports:

    check(cmds, ctx) -> str | None   a one-line block reason, or None to allow
    CASES                            [(expect_block, tool, input), ...] for --self-test

cmds is a list of normalize.Cmd(argv, cwd), one per simple command in a Bash call
(empty for file writes). ctx is a dict with: tool, cwd, command (the raw Bash text),
heredocs (bodies fed to a program), and writes ([(path, new_text), ...]).
"""
