from sqlalchemy import inspect

from database.database import engine


inspector = inspect(engine)

print("Tabelas encontradas:")

for tabela in inspector.get_table_names():
    print(f"- {tabela}")