Agentic docs audit
==================

Agentic docs audit runs a documentation audit with an AI agent, unattended, for hours,
without letting it touch anything outside your machine.

The agent follows a written audit method. It maps who reads the docs and what they come
to do, follows each of those jobs through the pages, runs tutorials and how-to guides in
a throwaway virtual machine, and records every place a reader would stop, with the page
quoted and the evidence labelled. It prepares the decisions a person has to make, and
stops there.

A supervisor script keeps the run going: it starts one short agent session after another,
switches to another free model when one keeps failing, and waits out rate limits. The
agent reads and records. It never files an issue, comments, pushes, or approves its own
work.

The kit is for technical writers, docs leads and maintainers who want an audit of a
documentation set they look after, grounded in evidence they can check, and who are
comfortable running a few commands in a terminal.


In this documentation
---------------------

.. list-table::
   :widths: 25 75

   * - :doc:`Tutorial <tutorials/first-audit>`
     - **Start here:** set up the kit and run the first session of a real audit.
   * - :doc:`How-to guides <how-to/index>`
     - **Step by step:** write a run prompt for your own docs, prepare the sandbox, run
       and monitor an audit, and read what it found.
   * - :doc:`Reference <reference/index>`
     - **Look it up:** the supervisor's settings and status lines, ``new-audit.py``, the
       agent's permissions, and the files an audit writes.
   * - :doc:`Explanation <explanation/index>`
     - **Understand:** how short sessions add up to a long run, what keeps the agent
       contained, and what its evidence can and can't tell you.


Project and community
---------------------

Agentic docs audit is an independent open-source project by Christoforos Kapsalis,
licensed under Apache-2.0. It isn't affiliated with or endorsed by the publishers of the
products in its examples.

* :doc:`Contribute <contribute/index>`
* :doc:`Release notes <release-notes/index>`
* `Report a problem or ask a question <https://github.com/C-Kapsalis/agentic-docs-audit/issues>`_


.. toctree::
    :hidden:
    :maxdepth: 2

    tutorials/index
    how-to/index
    reference/index
    explanation/index

.. toctree::
    :hidden:
    :maxdepth: 1

    release-notes/index
    contribute/index
