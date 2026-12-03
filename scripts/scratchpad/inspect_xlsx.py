import sys
import pandas as pd

path = sys.argv[1]
xls = pd.ExcelFile(path)
print("시트 목록:", xls.sheet_names)

for name in xls.sheet_names:
    df = xls.parse(name, header=None, nrows=15)
    print(f"\n=== 시트: {name} (상위 15행) ===")
    print(df.to_string())
