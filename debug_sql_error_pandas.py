import duckdb
import pandas as pd
import os

csv_file = "examples/test.csv"

conn = duckdb.connect(':memory:')
try:
    print("Loading CSV via Pandas...")
    df = pd.read_csv(csv_file)
    print("Pandas Columns:", df.columns.tolist())
    
    conn.register('csv_0', df)
    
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
