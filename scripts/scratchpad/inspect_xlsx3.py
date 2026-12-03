import sys
import pandas as pd

for path in sys.argv[1:]:
    print(f"\n\n########## {path} ##########")
    xls = pd.ExcelFile(path)
    print("시트 목록:", xls.sheet_names)
    for name in xls.sheet_names:
        df = xls.parse(name, header=None, nrows=12)
        print(f"\n=== 시트: {name} (상위 12행) ===")
        print(df.to_string())
