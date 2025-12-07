import duckdb
import os

csv_file = "examples/test.csv"
print(f"File exists: {os.path.exists(csv_file)}")

conn = duckdb.connect(':memory:')
try:
    print("Loading CSV...")
    conn.execute(f"CREATE TABLE csv_0 AS SELECT * FROM read_csv_auto('{csv_file}')")
    
    print("\nDescribing table:")
    schema = conn.execute("DESCRIBE csv_0").fetchall()
    for col in schema:
        print(col)
        
    print("\nAttempting problematic query:")
    query = 'SELECT DISTINCT "Description" FROM csv_0 WHERE "Description" IS NOT NULL LIMIT 10'
    print(f"Query: {query}")
    result = conn.execute(query).fetchall()
    print("Success!")
    print(result)

except Exception as e:
    print(f"\nERROR: {e}")
    
finally:
    conn.close()
