import pandas as pd
import time
import os

csv_file = 'bank_transactions.csv'
parquet_file = 'bank_transactions.parquet'

df = pd.read_csv(csv_file)

df.to_parquet(parquet_file, engine='pyarrow', compression='snappy')

csv_size = os.path.getsize(csv_file) / (1024 * 1024)
parquet_size = os.path.getsize(parquet_file) / (1024 * 1024)

print(f"Розмір CSV: {csv_size:.2f} МБ")
print(f"Розмір Parquet: {parquet_size:.2f} МБ")
print(f"Формат Parquet стиснув дані у {csv_size / parquet_size:.1f} разів.")

print("\n--- Середній баланс по містах ---")

start_csv = time.time()
df_csv = pd.read_csv(csv_file)
result_csv = df_csv.groupby('CustLocation')['CustAccountBalance'].mean().head()
end_csv = time.time()
time_csv = end_csv - start_csv
print(f"Час виконання запиту (CSV): {time_csv:.4f} секунд")

start_parq = time.time()
df_parq = pd.read_parquet(parquet_file, columns=['CustLocation', 'CustAccountBalance'])
result_parq = df_parq.groupby('CustLocation')['CustAccountBalance'].mean().head()
end_parq = time.time()
time_parq = end_parq - start_parq
print(f"Час виконання запиту (Parquet): {time_parq:.4f} секунд")

print(f"Parquet впорався у {time_csv / time_parq:.1f} разів швидше!")

print("\n--- Кількість клієнтів за статтю ---")

start_csv_2 = time.time()
df_csv_2 = pd.read_csv(csv_file)
result_csv_2 = df_csv_2['CustGender'].value_counts()
end_csv_2 = time.time()
time_csv_2 = end_csv_2 - start_csv_2
print(f"Час виконання запиту (CSV): {time_csv_2:.4f} секунд")

start_parq_2 = time.time()
df_parq_2 = pd.read_parquet(parquet_file, columns=['CustGender'])
result_parq_2 = df_parq_2['CustGender'].value_counts()
end_parq_2 = time.time()
time_parq_2 = end_parq_2 - start_parq_2
print(f"Час виконання запиту (Parquet): {time_parq_2:.4f} секунд")

print(f"Parquet впорався у {time_csv_2 / time_parq_2:.1f} разів швидше!")

print("\n--- Загальний баланс клієнтів із MUMBAI ---")

start_csv_3 = time.time()
df_csv_3 = pd.read_csv(csv_file)
result_csv_3 = df_csv_3[df_csv_3['CustLocation'] == 'MUMBAI']['CustAccountBalance'].sum()
end_csv_3 = time.time()
time_csv_3 = end_csv_3 - start_csv_3
print(f"Час виконання запиту (CSV): {time_csv_3:.4f} секунд")

start_parq_3 = time.time()
df_parq_3 = pd.read_parquet(parquet_file, columns=['CustLocation', 'CustAccountBalance'])
result_parq_3 = df_parq_3[df_parq_3['CustLocation'] == 'MUMBAI']['CustAccountBalance'].sum()
end_parq_3 = time.time()
time_parq_3 = end_parq_3 - start_parq_3
print(f"Час виконання запиту (Parquet): {time_parq_3:.4f} секунд")

print(f"Parquet впорався у {time_csv_3 / time_parq_3:.1f} разів швидше!")