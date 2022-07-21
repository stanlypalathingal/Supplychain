import pandas as pd
def findRange(df):
    df_cols=df.columns
    df_col_str_combination=[]
    df_col_numeric_combination=[]
    dateColumn = []
    # b=boolean i = integer u-unsigned f= folot c= comlex m=timedata M=datetime
    # https://numpy.org/doc/stable/reference/generated/numpy.dtype.kind.html
    for x in range(0,len(df_cols)):
        if(df[df_cols[x]].dtype.kind in 'iufc'):   
            print(df_cols[x], " -> ",df[df_cols[x]].min(),"   ",df[df_cols[x]].max())
            df_col_numeric_combination.append(df_cols[x])
        elif (df[df_cols[x]].dtype.kind in 'mM'):
            print(df_cols[x], " -> ",df[df_cols[x]].min(),"   ",df[df_cols[x]].max())
            dateColumn.append(df_cols[x])
        else:
            print(df_cols[x], " ->  ",df[df_cols[x]].unique())
            df_col_str_combination.append(df_cols[x])
    print("Strings :  ",df_col_str_combination)
    print("nuemeric :  ",df_col_numeric_combination)
    print("date :  ",dateColumn)
    print(len(df_col_numeric_combination))
    print(df_col_numeric_combination)

    print("\n")
    for y in range(0,len(df_col_numeric_combination)):
        # print(df_col_numeric_combination[y])
        agg_func_describe = {df_col_numeric_combination[y]: [min,max],dateColumn[0]: [min,max]}
        print(df.groupby(df_col_str_combination).agg(agg_func_describe).reset_index())
        print("\n")
# df =pd.read_csv("C:/Users/b9058657/OneDrive - Newcastle University/Personal storage/test1.csv",delimiter=",",names=["Sensor","Type","Units","time","Value","Flag"])
# df['time'] = pd.to_datetime(df['time'])

df =pd.read_csv("C:/Users/b9058657/OneDrive - Newcastle University/Personal storage/Supply chain logisitcs problem.csv")
print(df.columns)
a=list(input("Enter the date fileds, Use comma if there more than 1  ").split(','))
for x in range(0,len(a)):
    df[a[0]] = pd.to_datetime(df[a[0]],infer_datetime_format=True)
# df['Order Date'] = pd.to_datetime(df['Order Date'])

findRange(df)
# print(df['time'].dtype.kind)
