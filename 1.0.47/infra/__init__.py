"""Infrastructure layer.

All side-effects (filesystem IO, external services, adapters) live here.

Rules:
- infra MAY depend on: contracts + stdlib
- infra MUST NOT depend on: core/policy/sim/real/ui/bootstrap
"""
