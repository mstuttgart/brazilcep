# AGENTS.md

## Project Overview

BrazilCEP is a lightweight Python library for retrieving Brazilian postal address information (CEP) from multiple web services.

The library is used in production. Backward compatibility, reliability, simplicity, and maintainability are primary concerns.

## Development Environment

- Python 3.10–3.14.
- uv for dependency management.
- Setuptools for packaging.
- Just for development tasks.
- Ruff for linting and formatting.
- Mypy for static type checking.
- Pytest for testing.
- Prek for Git hooks.
- Sphinx for documentation.

Use the existing project configuration. Do not introduce alternative tools or dependencies without maintainer approval.

## Development Commands

Set up the environment:

```shell
uv sync --locked --extra dev --extra coverage --extra docs
```

Run development tasks:

```shell
uv run --extra dev just format
uv run --extra dev just lint
uv run --extra dev just test
uv run --extra dev just test-all
uv run --extra dev just hooks
uv run --extra dev --extra coverage just coverage
uv run --extra dev --extra docs just docs-build
uv run --extra dev --extra coverage --extra docs just check
```

Build the distribution:

```shell
uv build
```

## Public API and Compatibility

The following functions are permanent, first-class public APIs:

- `brazilcep.get_address_from_cep()`
- `brazilcep.async_get_address_from_cep()`

Preserve existing public signatures, import paths, return types, and exception compatibility unless a change is explicitly approved.

Additional client classes must remain optional. Existing consumers must not be required to instantiate classes or manage HTTP sessions.

Preserve the default web service, OpenCEP, unless explicitly instructed otherwise.

The address dictionary contains the following fields:

- `cep`
- `street`
- `complement`
- `district`
- `city`
- `uf`

## Architecture Guidelines

- Prefer simple, explicit implementations.
- Avoid unnecessary abstractions and premature optimization.
- Maintain consistent synchronous and asynchronous behavior.
- Preserve the separation between provider-specific behavior and shared functionality.
- Use standard library features whenever practical.
- Use type annotations for new and modified code.
- Follow Google-style docstrings.
- Keep fallback, retries, and caching opt-in.
- Do not replace the HTTP transport libraries without explicit approval.

## Testing Guidelines

- Add regression tests for confirmed defects.
- Use deterministic tests and mock external HTTP requests.
- Mark tests requiring external services with `pytest.mark.integration`.
- Preserve existing test coverage.
- Test synchronous and asynchronous behavior where applicable.
- Do not weaken assertions, suppress warnings, or skip failing tests to obtain a passing result.
- Do not run live integration tests unless explicitly requested.

When implementing a bug fix, demonstrate that the regression test fails before the fix and passes afterward whenever practical.

## Task Execution

For each assigned task:

1. Inspect the relevant implementation, tests, and configuration.
2. Identify constraints and acceptance criteria.
3. Implement only changes within the assigned scope.
4. Add or update relevant tests and documentation.
5. Run the appropriate validation commands.
6. Present the results for maintainer review.

Do not implement unrelated roadmap items or speculative improvements.

If requirements are ambiguous or conflict with existing public contracts, request clarification before making consequential changes.

## Git and GitHub Operations

Approval of an implementation does not automatically authorize unrelated Git or GitHub operations. Never overwrite or discard unrelated working-tree changes.

### Authorized after explicit maintainer approval

- Create development branches.
- Stage approved changes.
- Create commits.
- Push development branches.
- Create pull requests.
- Update pull request descriptions.
- Inspect GitHub issues and CI results.
- Reference completed issues using GitHub closing keywords.

### Always reserved for the maintainer

- Merge pull requests.
- Push directly to protected or default branches.
- Force-push or rewrite shared history.
- Delete remote branches.
- Close issues manually.
- Change package versions.
- Create release tags or modify existing Git tags.
- Publish packages.
- Modify repository settings, release credentials or secrets.

## Completion Report

At the end of each task, report:

- Summary of changes.
- Files modified.
- Technical decisions and their rationale.
- Tests added or updated.
- Validation commands and their results.
- Backward compatibility implications.
- Known limitations and unresolved issues.
- Suggested follow-up work, without implementing it.

Never claim that a validation passed unless it was actually executed.

## Definition of Done

A task is ready for review when:

- Its acceptance criteria are satisfied.
- Relevant tests pass.
- Static analysis passes.
- Public API compatibility is preserved.
- Documentation is updated where necessary.
- Changes remain within the assigned scope.
- Limitations and unresolved issues are explicitly documented.

Final approval remains the responsibility of the maintainer.

## Documentation Guidelines

- Treat README.md as a minimal project landing page.
- Preserve its existing visual identity, centered logo, centered navigation links, and overall layout.
- Do not redesign, reorganize, or expand README.md unnecessarily.
- Add information to README.md only when essential to project discovery, installation, or basic usage.
- Place detailed technical explanations, advanced examples, API contracts, and architectural decisions in the dedicated documentation.
- Maintain architecture documentation with diagrams that explain module responsibilities, dependencies, and request flows.
- Keep architecture diagrams consistent with the actual implementation.
- Prefer maintainable, version-controlled diagram sources.
- Preserve the educational value of the project by documenting important architectural decisions and their rationale.

## Architectural Philosophy and Scope

BrazilCEP follows the Unix philosophy: do one thing and do it well.

Its primary responsibility is to retrieve address information from a Brazilian postal code (CEP), abstracting provider-specific behavior through a simple, reliable and consistent interface.

- Prefer simplicity, correctness, maintainability and backward compatibility over feature expansion.
- Keep the functional API as a first-class interface.
- Avoid speculative abstractions and optimizations without demonstrated user needs.
- Prefer stateless operations and automatic resource management.
- Leave caching, persistence, retry policies, provider fallback, rate limiting and business rules to consuming applications unless a concrete need justifies their inclusion.
- Respect provider usage policies and restrictions. Do not introduce mechanisms intended to circumvent provider limits.
- Evaluate new providers based on demonstrated user needs, reliability, maintenance costs and meaningful benefits.
- Do not introduce paid or authenticated providers without explicit maintainer approval.
- Provide meaningful, structured errors that allow consumers to make their own recovery decisions.
- Do not expand the library's scope merely because an upstream provider offers additional capabilities.

Persistent HTTP clients, automatic resilience mechanisms and address caching are deferred architectural proposals, not current implementation requirements.

Any expansion of these responsibilities requires explicit maintainer approval.
