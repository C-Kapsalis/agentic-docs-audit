Back up Lantern
===============

This page is for operators.

Jump to `Restore <#restore>`_ if you already have a backup.

.. code-block::bash

   lanternctl backup --to /var/backups/lantern

Apply this schedule to back up every night:

.. code-block:: yaml

   schedule:
   name: nightly
     at: “02:00”

.. image:: ../_static/backup-screen.png

Storage is described in the `object storage guide <https://old-wiki.example.net/storage/buckets>`_
and the `retention guide <https://old-wiki.example.net/storage/buckets>`_.

Restore
-------

Stop the service first. Otherwise the restore may fail part way and leave the database half written.

  .. code-block:: bash

     lanternctl restore --from /var/backups/lantern
