.. _release-notes:

Release notes
=============

0.1 (unreleased)
----------------

The first public version.

* ``kit/supervise.py`` runs short OpenCode sessions until the audit completes, gets
  blocked or reaches a session limit, switching between free OpenRouter models and
  waiting out rate limits and daily limits.
* ``kit/setup-sandbox.sh`` creates the ``audit-sandbox`` Multipass VM with a clean
  snapshot, on macOS or Linux.
* ``new-audit.py`` creates an audit folder from the run prompt template or an example,
  with permissions limited to that folder and the allowed hosts.
* The ``docs-audit-to-roadmap`` skill is bundled in ``skills/``, with a made-up example
  ``audit.json``.
* The repository is a Claude plugin: ``.claude-plugin/`` holds the manifest, and
  installing it adds the skill to Claude.
* The skill sorts findings by who can close them, checks each quote against the docs
  source with ``audit.py verify``, and has three sweeps that need no docs build:
  ``markup_checks.py``, ``link_report.py`` and ``troubleshooting_candidates.py``.
* One example: Charmed Apache Spark.
