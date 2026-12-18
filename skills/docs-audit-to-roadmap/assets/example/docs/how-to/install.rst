Install Lantern
===============

This guide is intended for system admins.

.. note::
   Lantern needs PostgreSQL 14 or later.

.. note::
   The database must be named ``lantern``.

Install the package
-------------------

.. code-block:: bash

   sudo apt update
   sudo apt install lantern --channel=2/edge

Connect the database
--------------------

Set DATABASE_URL to postgres://lantern@localhost/lantern.

.. code-block:: bash

   sudo lanternctl config set DATABASE_URL=postgres://lantern@localhost/lantern --restart --wait-for-ready --timeout=120 --log-level=debug

.. warning::
   Restart the service by hand after this command. This is needed because of
   `this bug <https://tracker.example.org/lantern/issues/41>`_.

Check the service with `lanternctl status`. You should see output like this:

.. code-block:: bash

   NAME      STATE     SINCE
   lantern   running   2 minutes ago

If the service does not start, check that the database accepts connections.

Open the web page
-----------------

The steps are:
1. Open http://127.0.0.1:8080 in a browser.
2. Sign in with the account you created.

See the `PostgreSQL manual <https://db.example.org/docs/current/client-auth>` for how to allow local connections,
and `Create a role`_ on the same site.

.. _Create a role: https://db.example.org/docs/current/
