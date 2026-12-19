.. _contribute:

Contribute
==========

Issues and pull requests are welcome on
`GitHub <https://github.com/C-Kapsalis/agentic-docs-audit>`_.

Report a problem
----------------

Open an issue with what you ran, what you expected and what happened. For a problem
during a run, include the last lines of ``logs/supervisor.log`` and of the session log
it points to. Leave out anything from the audit folder you wouldn't want public:
cloned repositories, findings and drafts may describe a product that isn't yours.

Add an example
--------------

An example is a folder in ``examples/`` with three files:

* ``RUN-PROMPT.md``: the template with sections 4 to 6 filled in for one docs set.
  Leave the "My answers" block as a ``FILL IN`` block, since only the person running
  the audit can answer it.
* ``domains.txt``: the hosts the agent may fetch from, one per line.
* ``README.md``: the product, the command that creates the audit, and a line saying
  the example isn't affiliated with the product's publisher.

Use only public information about the product and its docs. Write hypotheses as
suspicions to test, not as findings.

Change the docs
---------------

The documentation is in ``docs/`` and builds with the Sphinx Stack:

.. code-block:: bash

   cd docs
   make run

This creates a virtual environment, builds the docs, and serves them at
``http://127.0.0.1:8000``, rebuilding as you edit. Before opening a pull request, run
``make spelling`` and ``make linkcheck``.

Pages follow the Diátaxis structure: a tutorial, how-to guides, reference and
explanation.
