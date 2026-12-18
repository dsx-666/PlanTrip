import pandas as pd
datas = pd.read_csv("AdminCode.csv",encoding='GBK')
city_dict = dict()
for i in range(len(datas)):
    city_dict[datas.iloc[i,0]] = int(datas.iloc[i,2])
print(city_dict)
