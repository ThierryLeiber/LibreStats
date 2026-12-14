from ward import report
from openpyxl import Workbook, load_workbook
data = [['ID','Ancienneté','Formation h']]
for i,(a,b) in enumerate([(1,10),(2,12),(3,9),(4,14),(6,26),(7,30),(8,28),(9,32),(12,45),(13,48),(14,40),(16,54)],1):
    data.append([f'S{i:02}',a,b])
wb = Workbook()
sheet = wb.active
sheet.title='Exemple'
for row in data:
    sheet.append(row)
for col in 'ABC':
    sheet.column_dimensions[col].width=20
sheet.auto_filter.ref = 'A1:C13'
wb.save('Exemple.xlsx')
report(data, 3, 'Rapport-Ward.xlsx')
s = load_workbook('Rapport-Ward.xlsx').active
assert [s.cell(i,2).value for i in range(22,25)] == [4,4,4]
assert len(s._images)==1 and s['A19'].value == 'S12'
print('Ward 12 observations, 3 x 4, diagram OK')
