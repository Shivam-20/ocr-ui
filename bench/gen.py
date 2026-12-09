from PIL import Image, ImageDraw, ImageFont, ImageFilter
import json, os
F='/System/Library/Fonts/Supplemental/'
def font(n,s):
    try: return ImageFont.truetype(n,s)
    except: return ImageFont.truetype(F+'Arial.ttf',s)
cases={
 "01_symbols": (["Total: €1,299.50 (incl. 18% GST) — paid ✓",
                 "Ratio 3/4 ≈ 0.75; temp −5°C ± 0.2", "Copyright © 2025 ™ ® § ¶ • …"], F+'Arial Unicode.ttf',30,'white','black'),
 "02_code":    (['def f(x: int) -> dict[str, list]:', '    return {"k": [x**2, x // 3, x % 7]}',
                 'if a != b && c >= d || !e: print(f"{a!r}")', 'regex = r"^\\w+@[a-z]+\\.(com|io)$"'], '/System/Library/Fonts/Menlo.ttc',26,'#1e1e1e','#d4d4d4'),
 "03_accents": (["Café naïve façade — Zürich, São Paulo, Kraków", "Señor Müller paid ¥500 & £20 at 9:45 a.m."], F+'Georgia.ttf',30,'#fffbe6','#222'),
 "04_password":(["User: admin_01  Pass: P@$$w0rd!#%&*", "Token: sk-Ab3$_9xZ+/=~`'\"<>?;:", "Path: C:\\Users\\dev\\file (1).txt"], F+'Courier New.ttf',28,'white','black'),
 "05_small":   (["Small 14px text: invoice #INV-2025/0042 dated 03-12-2025", "Qty 2 x Rs.149.00 = Rs.298.00 | Tax 5% | Net: 312.90"], F+'Arial.ttf',14,'white','#333'),
 "06_math":    (["E = mc²  a² + b² = c²  H₂O", "∑ x_i ≤ ∞,  √2 ≈ 1.414,  π ≈ 3.14159", "x ∈ A ∩ B ⇒ x ∉ ∅"], F+'Arial Unicode.ttf',30,'white','black'),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))
truth={}
for name,(lines,fp,size,bg,fg) in cases.items():
    f=font(fp,size); w=max(int(f.getlength(l)) for l in lines)+60
    img=Image.new('RGB',(w,len(lines)*int(size*1.7)+40),bg); d=ImageDraw.Draw(img)
    for i,l in enumerate(lines): d.text((30,20+i*int(size*1.7)),l,fill=fg,font=f)
    img.save(name+'.png'); truth[name]="\n".join(lines)
# noisy/blurred photo-like
img=Image.open('03_accents.png').rotate(3,expand=True,fillcolor='#ddd').filter(ImageFilter.GaussianBlur(0.8))
img.save('07_rotated_blur.png'); truth['07_rotated_blur']=truth['03_accents']
json.dump(truth,open('truth.json','w'),ensure_ascii=False,indent=1)
