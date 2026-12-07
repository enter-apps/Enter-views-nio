import os, pathlib, psycopg
with psycopg.connect(os.environ["DATABASE_URL"]) as c:
    c.execute(pathlib.Path(__file__).with_name("schema.sql").read_text())
print("schema ok")
