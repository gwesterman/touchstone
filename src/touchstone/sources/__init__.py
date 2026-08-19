"""Ingest adapters. Each one turns some inbound feed into Opportunity objects."""

from . import github_bounties

REGISTRY = [github_bounties]
