import pandas as pd

df_benchmark = pd.DataFrame()
df_benchmark = pd.read_csv("benchmarking.csv",header=0)
print(df_benchmark)