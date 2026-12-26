"""Small synthetic fixture generator, inspired by Pawel Huryn's MIT dummy-dataset skill."""
import csv
import io
import json
import re


def dummy_data(message):
    m=re.fullmatch(r'dummydata:\s*(csv|json)\s+([0-9]{1,2})',message.strip(),re.I)
    if not m or not 1<=int(m[2])<=20:
        return 'Bhai, use dummydata: csv 5 or dummydata: json 5 (1–20 rows).'
    records=[dict(id=i,item='sample-'+str(i),quantity=1+(i*3)%12,category=('alpha','beta','gamma')[i%3]) for i in range(1,int(m[2])+1)]
    if m[1].lower()=='json':return json.dumps(records,ensure_ascii=True,separators=(',',':'))
    output=io.StringIO(); writer=csv.DictWriter(output,fieldnames=list(records[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(records)
    return output.getvalue().rstrip()
