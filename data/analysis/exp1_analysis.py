import pandas as pd
import numpy as np

# Data Framaes
df1_1 = pd.read_csv("exp1_001.csv")
df1_2 = pd.read_csv("exp1_444.csv")
df1_3 = pd.read_csv("exp1_777.csv")

for df in (df1_1, df1_2, df1_3):
    print(df.head())


