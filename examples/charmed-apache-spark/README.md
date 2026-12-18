# Example: Charmed Apache Spark

A run prompt for auditing the [Charmed Apache Spark documentation](https://canonical.com/data/spark/docs/latest/), built from public information only: the docs source repository, the published site, and the upstream Apache Spark and Apache Kyuubi docs.

```bash
python3 new-audit.py spark --product "Charmed Apache Spark" --example charmed-apache-spark
```

Then fill in the block in section 4 of `audits/spark/RUN-PROMPT.md` with your own answers. The readers and hypotheses in section 5 are starting points; change them to what you know.

This example isn't affiliated with or endorsed by the product's publisher. The audit only reads; it files nothing.
