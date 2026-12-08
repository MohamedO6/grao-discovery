"""Build the Arabic GRAO field guide from real interface images.

Install tools/requirements-guide.txt, then run with Python from the repo root.
Uses installed Tahoma/Arial (Windows) or DejaVu Sans (Linux). No font files are
redistributed. Screenshots are collected by the browser audit via the local form.
"""
from pathlib import Path
import json
import shutil
import re
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, Color
from reportlab.lib.pagesizes import A4

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'docs/guide/assets'
OUT=ROOT/'output/pdf/GRAO_User_Guide_AR.pdf'
W,H=A4
M=43
WIDTH=W-2*M
INK='#252B2D'; SECONDARY='#5D685E'; ORANGE='#B94720'; GREEN='#28604A'; PAPER='#F3F4EF'; BORDER='#D6DDD0'; BLUE='#335A81'
AR=re.compile(r'[\u0600-\u06ff\ufb50-\ufeff]')


def font_path(bold=False):
    choices=[Path('C:/Windows/Fonts')/('tahomabd.ttf' if bold else 'tahoma.ttf'),
             Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')]
    for path in choices:
        if path.exists(): return str(path)
    raise RuntimeError('Install Tahoma or DejaVu Sans to render Arabic text.')


pdfmetrics.registerFont(TTFont('Guide',font_path()))
pdfmetrics.registerFont(TTFont('GuideBold',font_path(True)))


def visual(text):
    return get_display(arabic_reshaper.reshape(str(text)),base_dir='R') if AR.search(str(text)) else str(text)


def lines(text,width,size,font='Guide'):
    result=[]
    for paragraph in str(text).split('\n'):
        line=''
        for word in paragraph.split():
            candidate=(line+' '+word).strip()
            if line and pdfmetrics.stringWidth(visual(candidate),font,size)>width:
                result.append(line);line=word
            else: line=candidate
        result.append(line)
    return result


class Guide:
    def __init__(self):
        OUT.parent.mkdir(parents=True,exist_ok=True)
        self.pdf=canvas.Canvas(str(OUT),pagesize=A4)
        self.pdf.setTitle('GRAO Discovery - دليل الاستخدام الكامل')
        self.pdf.setAuthor('GRAO Discovery')
        self.pdf.setSubject('Arabic user guide: operation, evidence review, scheduling, repairs and onboarding')
        self.page=0;self.y=H-100

    def text(self,text,x,y,size=11.5,font='Guide',color=INK,right=True):
        self.pdf.setFillColor(HexColor(color));self.pdf.setFont(font,size)
        (self.pdf.drawRightString if right else self.pdf.drawString)(x,y,visual(text))

    def paragraph(self,text,size=11.2,color=SECONDARY,bold=False,gap=12,width=WIDTH):
        font='GuideBold' if bold else 'Guide';leading=size*1.85
        for line in lines(text,width,size,font):
            self.check(leading)
            self.text(line,W-M,self.y,size,font,color)
            self.y-=leading
        self.y-=gap

    def check(self,needed):
        if self.y-needed<55:
            raise RuntimeError(f'Page {self.page} overflows at y={self.y:.1f} (need {needed:.1f}). Shorten or split its content.')

    def title(self,title,subtitle,section=None):
        self.page+=1
        self.pdf.setFillColor(HexColor('#FFFFFF'));self.pdf.rect(0,0,W,H,fill=1,stroke=0)
        self.pdf.setFillColor(HexColor(PAPER));self.pdf.rect(0,H-58,W,58,fill=1,stroke=0)
        self.text('grao / Discovery',M,H-35,13,'GuideBold',INK,False)
        self.text('دليل الاستخدام',W-M,H-35,10,'Guide',SECONDARY)
        self.pdf.setStrokeColor(HexColor(BORDER));self.pdf.line(M,47,W-M,47)
        self.text('GRAO field guide  /  v1.1',M,28,8,'Guide',SECONDARY,False)
        self.text(f'{self.page:02}',W-M,27,10,'GuideBold',ORANGE)
        self.pdf.bookmarkPage(f'page-{self.page}')
        self.pdf.addOutlineEntry(title,f'page-{self.page}',level=0)
        self.y=H-98
        if section:
            self.text(section,M,self.y+2,10,'GuideBold',ORANGE,False)
        title_size=25
        allowed=WIDTH-(pdfmetrics.stringWidth(section,'GuideBold',10)+24 if section else 0)
        while title_size>19 and pdfmetrics.stringWidth(visual(title),'GuideBold',title_size)>allowed:title_size-=.5
        self.text(title,W-M,self.y,title_size,'GuideBold',INK)
        self.y-=31
        self.text(subtitle,W-M,self.y,10,'Guide',SECONDARY)
        self.y-=28

    def sub(self,text):
        self.check(36)
        self.y-=4;self.text(text,W-M,self.y,14,'GuideBold',INK);self.y-=25

    def control(self,label,description):
        label_lines=lines(label,WIDTH-22,10.3,'GuideBold')
        label_height=17*len(label_lines)+10
        self.check(label_height+12)
        self.pdf.setFillColor(HexColor(PAPER));self.pdf.roundRect(M,self.y-label_height+19,WIDTH,label_height,4,fill=1,stroke=0)
        for i,line in enumerate(label_lines):self.text(line,M+11,self.y+1-i*17,10.3,'GuideBold',BLUE,False)
        self.y-=label_height+5
        self.paragraph(description,size=10.8,gap=9)

    def note(self,text):
        size=10.2;leading=18
        wrapped=lines(text,WIDTH-28,size)
        height=len(wrapped)*leading+23
        self.check(height+10)
        self.pdf.setFillColor(HexColor('#F7EEE4'));self.pdf.roundRect(M,self.y-height+10,WIDTH,height,5,fill=1,stroke=0)
        self.pdf.setFillColor(HexColor(ORANGE));self.pdf.rect(W-M-3,self.y-height+10,3,height,fill=1,stroke=0)
        y=self.y-8
        for line in wrapped:
            self.text(line,W-M-14,y,size,'Guide',INK);y-=leading
        self.y-=height+8

    def figure(self,name,caption,max_height=228):
        path=ASSETS/(name+'.jpg')
        with Image.open(path) as image:
            iw,ih=image.size
        scale=min(WIDTH/iw,max_height/ih)
        w,h=iw*scale,ih*scale
        self.check(h+39)
        x=(W-w)/2
        self.pdf.setFillColor(HexColor(PAPER));self.pdf.roundRect(x-1,self.y-h-1,w+2,h+2,4,fill=1,stroke=0)
        self.pdf.drawImage(str(path),x,self.y-h,width=w,height=h,preserveAspectRatio=True,mask='auto')
        self.y-=h+17
        self.text(caption,W-M,self.y,9,'Guide',SECONDARY)
        self.y-=22

    def table(self,headers,rows,widths=None,size=9.6):
        widths=widths or [1/len(headers)]*len(headers)
        widths=[WIDTH*v/sum(widths) for v in widths]
        def row(cells,header=False,index=0):
            font='GuideBold' if header else 'Guide'
            wrapped=[lines(t,width-18,size,font) for t,width in zip(cells,widths)]
            rh=max(len(s) for s in wrapped)*17+18
            self.check(rh+5)
            self.pdf.setFillColor(HexColor('#E8EDE1' if header else '#F9FAF6' if index%2==0 else '#FFFFFF'))
            self.pdf.rect(M,self.y-rh,WIDTH,rh,fill=1,stroke=0)
            x=W-M
            for cell,cell_lines,width in zip(cells,wrapped,widths):
                y=self.y-17
                for line in cell_lines:
                    self.text(line,x-9 if AR.search(str(cell)) else x-width+9,y,size,font,INK, bool(AR.search(str(cell))))
                    y-=17
                x-=width
            self.pdf.setStrokeColor(HexColor(BORDER));self.pdf.line(M,self.y-rh,W-M,self.y-rh)
            self.y-=rh
        row(headers,True)
        for i,cells in enumerate(rows): row(cells,index=i)
        self.y-=16

    def end(self):self.pdf.showPage()


def build():
    g=Guide()
    # 01 / Cover
    g.title('دليل الاستخدام الكامل','GRAO Discovery / Cairo plant / Version 1.1','FIELD GUIDE')
    g.paragraph('من مستندات المصنع إلى خطة تشغيل يمكن مراجعتها والتحقق منها.',size=18,color=INK,bold=True,gap=22)
    g.figure('overview','واجهة مساحة العمل بعد مراجعة القواعد واعتمادها.',max_height=315)
    g.paragraph('دليل عملي للمستخدمين الجدد، المهندسين، والمشاركين في التجربة. يشرح الشاشات الست، رحلة الاستخدام، حالات الفشل، وقراءة النتائج وتصديرها.',size=12,gap=18)
    g.note('هذه بيئة محاكاة محلية بمستندات ومعدات تجريبية. لا تتصل بمعدات مصنع حقيقية. الصور مأخوذة من النسخة العاملة، وليست نماذج تصميم ثابتة.')
    g.end()
    # 02 / Contents and quick start
    g.title('ابدأ من هنا','خمس دقائق تكفي لتجربة الدورة الأساسية','01 / Getting started')
    g.paragraph('افتح http://127.0.0.1:3000 بعد تشغيل الخدمة. المستندات الأربعة والمعدات الست موجودة مسبقًا. وضع Replay لا يحتاج إلى مفتاح API.',gap=10)
    for label,text in [
      ('1. Plant overview','لاحظ أن الخطة الأولية قد تحقق أهداف الإنتاج، بينما تعرض ست مخالفات لقواعد المصنع. هذا جزء مقصود من السيناريو.'),
      ('2. Run discovery','استخرج القواعد من المستندات. المتوقع 11 قاعدة مرشحة: 7 للمراجعة، و3 مرفوضة، وواحدة تحتاج إلى توضيح.'),
      ('3. Rule review / Approve','افتح الدليل النصي لكل قاعدة، واكتب اسم المراجع، ثم اعتمد القواعد السبع الصحيحة. يتغير الجدول بعد كل قرار.'),
      ('4. Shift schedule','قارن الخطة الأولية بالخطة المراجعة. جرّب هبوط القدرة إلى 65 kW، ثم طبّق إصلاح الطاقة الشمسية إن ظهر.'),
      ('5. Decision record','تأكد من نتيجة فحص قواعد المصنع، ثم نزّل شهادة JSON. جرّب Benchmark lab للمقارنة بين المسارات.')]:g.control(label,text)
    g.note('ترتيب الدليل: الشاشات والمستندات ص 3-6، الاكتشاف والمراجعة ص 7-9، الجدولة والطاقة والأعطال ص 10-13، الشهادة والمقارنة ص 14-15، التشغيل والدعم ص 16-20.')
    g.end()
    # 03 / Navigation
    g.title('خريطة مساحة العمل','ست شاشات مترابطة وخطوة تالية واضحة','02 / Workspace')
    g.figure('quick-start','Open quick start يفتح مسارًا إرشاديًا من أي شاشة.',max_height=225)
    g.table(['الشاشة','ماذا تفعل فيها؟'],[
      ['Plant overview','تابع الطاقة، حالة المعدات، نتائج التحقق، وأرقام الوردية.'],
      ['Documents & evidence','اقرأ الصفحات، افتح PDF، واربط الاقتباس بالقاعدة.'],
      ['Rule review','ابحث في القواعد واتخذ قرار الموافقة أو الرفض أو الإيقاف للمراجعة.'],
      ['Shift schedule','قارن الخطط، افحص منحنى القدرة، واختبر تغيّر ظروف المصنع.'],
      ['Decision record','راجع الأدلة والبصمات ونتائج التحقق، ثم صدّر JSON.'],
      ['Benchmark lab','شغّل مقارنة قابلة لإعادة الاختبار على 18 مثالًا مصنفًا.'],
    ],[.37,.63],size=9.5)
    g.paragraph('الشريط الإرشادي أعلى المحتوى يقترح الخطوة التالية حسب الحالة. روابط الشاشات تحفظ عنوانًا مباشرًا مثل #review، وتعمل مع الرجوع والتقدم في المتصفح.',size=10.5,gap=0)
    g.end()
    # 04 / Overview
    g.title('اقرأ حالة المصنع','Plant overview','03 / Plant overview')
    g.figure('overview','الخريطة تُظهر ما يعمل في الساعة المختارة، وليست قياسًا مباشرًا من معدات حقيقية.',max_height=236)
    g.control('View dispatch at','حرّك شريط الوقت بين 08:00 و17:00. كل خانة تمثل ساعة تنتهي عند بداية الساعة التالية. يمكن استخدام أسهم لوحة المفاتيح بدل السحب.')
    g.control('Plant compliance','يقارن الجدول بقواعد المصنع المرجعية المعروفة. Ready within the model تعني أنه يحقق هذه القواعد داخل النموذج الحالي.')
    g.control('Checks passed / Against admitted rules','الفحص المستقل يختبر القواعد المعتمدة فقط. قد ينجح هذا الفحص في الخطة الأولية رغم وجود مخالفات لقواعد المصنع؛ اقرأ النتيجتين معًا.')
    g.control('This shift / Asset register','Peak demand ذروة القدرة، Energy cost تكلفة الطاقة، Energy use الاستهلاك، وMachine starts عدد بدايات التشغيل. الجدول السفلي يقارن الهدف بعدد ساعات التشغيل الفعلية.')
    g.end()
    # 05 / Documents
    g.title('المستند هو نقطة البداية','Documents & evidence','04 / Evidence')
    g.figure('documents','الاقتباس المرتبط بالقاعدة يظهر بلون مميز داخل صفحة المصدر.',max_height=237)
    g.control('Document register','اختر مستندًا من القائمة. ستجد النسخة والتاريخ وعدد الصفحات وبصمة SHA-256. اضغط Open PDF لفتح الملف الأصلي.')
    g.control('Linked rules','اختيار قاعدة يحدد الاقتباس في الصفحة. ومن Rule review يمكنك الانتقال مباشرة إلى المستند ورقم الصفحة باستخدام رابط المصدر.')
    g.control('Upload PDF','اسحب ملفًا إلى مساحة الرفع أو استخدم اختيار الملفات. الحد 20 MB و100 صفحة. يجب أن يحتوي PDF على نص قابل للاستخراج؛ الملفات المصورة تحتاج OCR قبل الرفع.')
    g.note('بعد رفع مستند، اضغط Run discovery حتى تُستخرج قواعده. الرفع وحده لا يحوّل النص إلى قيود ولا يعتمد أي قاعدة. يظهر المستند الجديد في القائمة ويتم اختياره تلقائيًا.')
    g.end()
    # 06 / Corpus
    g.title('افهم مصادر السيناريو','أربعة مستندات صُممت لاختبار جودة المراجعة','05 / Sample sources')
    g.table(['المصدر','المحتوى الرئيسي','ما الذي يحتاج الانتباه؟'],[
      ['Equipment Operations Manual / v2.0','تشغيل الضاغط مع A وB، والمضخة مع المعالجة الحرارية.','إعفاء خاص بموديل CP-X100 لا ينطبق على CP-X200؛ وتوجيه غامض عن الرياح والغبار.'],
      ['SOP-04 Line Sequencing / v1.1','تعليمات قديمة لبدء A، وتسلسل B بعد اكتمال A.','إلغاء القسم 2 لا يلغي قاعدة تسلسل التشغيل في القسم 3.'],
      ['ECN-2026-03 / v3.0','تشغيل A متصلًا 180 دقيقة، ومبرّد C مع ساعة تبريد لاحقة.','القاعدة الحرجة تحتاج موافقة المهندس. 180 دقيقة تُحوّل إلى ثلاث خانات ساعية.'],
      ['MWO-408 & Shift Memorandum / v1.0','عزل C للصيانة من 11:00 إلى 13:00.','المذكرة غير الرسمية تقترح التشغيل في نفس الوقت؛ لا تتجاوز أمر الصيانة.'],
    ],[.29,.34,.37],size=10)
    g.sub('استخدام مستندات جديدة')
    g.paragraph('في Replay تُقرأ صيغ لغوية محددة ومدعومة. رفع أي PDF لا يضمن فهم كل صياغاته. راجع الاقتباس والنوع والمعاملات قبل الاعتماد، واستخدم الحالات الغامضة لاختبار أن النظام يحجزها بدل اختراع معنى لها.')
    g.note('مستندات التجربة اصطناعية. تاريخ رفع الملف ليس دليلًا على أنه أحدث تعليمات هندسية، ووجود جملة في PDF لا يجعلها صحيحة أو قابلة للتنفيذ تلقائيًا.')
    g.end()
    # 07 / Discovery
    g.title('كيف تُكتشف القواعد؟','Run discovery / Inside the discovery audit','06 / Discovery')
    g.control('Reader','يقرأ الصفحات ويقترح قواعد، مع اقتباس حرفي ورقم الصفحة وهوية المعدة. القاعدة في هذه المرحلة مرشحة للمراجعة فقط.')
    g.control('Sceptic','يفحص وجود الاقتباس في المصدر، ومطابقة موديل المعدة، والتعليمات التي حل محلها إصدار أحدث، والتعارض الصريح بين التشغيل وأمر الصيانة.')
    g.control('Steward','يوحّد الوحدات، ويتحقق من المعاملات، ثم يوجّه القاعدة إلى المراجعة أو الرفض أو طلب التوضيح. القواعد الصحيحة الجديدة تبدأ بانتظار المراجعة.')
    g.sub('تابع النتيجة بدل قراءة كل السجل')
    g.paragraph('تعرض Rule review أعداد القواعد الجاهزة، والمرفوضة، والمحتاجة إلى توضيح. افتح Inside the discovery audit إذا أردت رؤية أحداث المراحل الثلاث وتوقيتها. المراحل متسلسلة باستخدام LangGraph.')
    g.sub('المقصود بوضع Replay')
    g.paragraph('يستخدم الاستخراج صيغًا محددة وقواعد تدقيق مكتوبة في الكود. لا يتم استدعاء نموذج لغوي حي في هذا الوضع. تفعيل Gemini أو Groq أو Ollama يجعل Reader يستخدم المزود المتاح، بينما يبقى قبول القيود والتحقق الرياضي محكومين بالكود.')
    g.note('إعادة الاكتشاف لا تلغي مراجعة سابقة لنفس هوية القاعدة. أي قاعدة ذات دليل مختلف أو معاملات مختلفة لها هوية مرتبطة بمصدرها، وتحتاج المراجعة المناسبة.')
    g.end()
    # 08 / Review
    g.title('اتخذ قرارًا على دليل واضح','Rule review','07 / Human review')
    g.figure('rule-review','ابدأ بفلتر To review لتركيز المراجعة على القواعد السبع الصحيحة.',max_height=184)
    g.control('Find a rule or source…','ابحث بالاسم أو الاقتباس أو عنوان المصدر. استخدم All rules وTo review وApproved وExcluded لتقليل ما يظهر أمامك.')
    g.control('Reviewed by / Evidence & audit','اكتب اسم المراجع ثم افتح تفاصيل الدليل. اقرأ الاقتباس وملاحظات التدقيق قبل اتخاذ القرار. اسم المراجع علامة في سجل التجربة وليس تسجيل دخول موثقًا.')
    g.table(['القرار','النتيجة'],[['Approve','اعتماد قاعدة ذات دليل صالح، وتسجيل المراجع والوقت، ثم إعادة حساب الجدول.'],['Reject','استبعاد القاعدة من القيود التي تصل إلى المحرك.'],['Hold','حجز القاعدة للمراجعة والتوضيح؛ لا تُطبق على الجدول.']],[.24,.76],size=10)
    g.note('تعطيل Approve في قاعدة مرفوضة ليس خطأ في الواجهة. يجب حل مشكلة الدليل أو الموديل أو المعنى أولًا. تغيير الحالة إلى Hold لا يتجاوز فحص المصدر.')
    g.end()
    # 09 / Rules
    g.title('ما الذي ستعتمده في المثال؟','القواعد الصحيحة وحالات الاستبعاد','08 / Scenario rules')
    g.table(['القاعدة الصحيحة','المعنى التنفيذي'],[
      ['تشغيل A المتصل','ثلاث ساعات متصلة على الأقل بعد البداية.'],['تسلسل A ثم B','لا يبدأ B قبل اكتمال جميع خانات تشغيل A.'],['هواء A','الضاغط يعمل مع A.'],['هواء B','الضاغط يعمل مع B.'],['دورة مياه C','المضخة تعمل طوال تشغيل المعالجة الحرارية C.'],['تبريد C','المبرّد يعمل مع C ولمدة ساعة إضافية بعده.'],['عزل الصيانة','C متوقف من 11:00 إلى 13:00.'],
    ],[.35,.65],size=10)
    g.sub('الأربع التي لا ينبغي إدخالها مباشرة إلى المحرك')
    g.paragraph('إعفاء CP-X100 مرفوض لاختلاف الموديل. تشغيل A على دفعات قصيرة مرفوض لأنه من قسم ملغى. طلب تشغيل C أثناء الصيانة مرفوض للتعارض. التوجيه عن الرياح والغبار يحتاج توضيحًا لأنه لا يحدد قيدًا قابلًا للتنفيذ.')
    g.note('بعد اعتماد السبع الصحيحة، المفترض أن تصل إلى خطة تحقق قواعد المصنع. في التشغيل الاعتيادي للمثال يظهر 27 فحصًا مستقلًا ناجحًا؛ قد يزيد العدد عند إضافة خانات أعطال.')
    g.end()
    # 10 / Schedule
    g.title('اقرأ الجدول وقارنه','Shift schedule','09 / Scheduling')
    g.figure('schedule','Starting plan مقابل Reviewed plan في نفس أفق التخطيط.',max_height=245)
    g.control('Starting plan / Reviewed plan','كل صف يمثل معدة، وكل عمود يمثل ساعة. RUN تعني التشغيل. اللون يرتبط بالمعدة، والمخالفة لها تمييز ونص وصفي؛ لا تعتمد على اللون وحده.')
    g.control('Show current only / Compare with baseline','بدّل بين عرض الخطة المراجعة وحدها والمقارنة مع الخطة الأولية. Starting plan يحفظ نتيجة البداية حتى بعد إدخال تغيّرات لاحقة.')
    g.control('Solve & verify','ينشئ Snapshot جديدًا من الحالة الحالية والقواعد المعتمدة، ثم يحل المسألة ويفحصها مستقلًا ويصدر سجل قرار. تغيير حالة قاعدة يعيد هذه الدورة تلقائيًا.')
    g.note('الفترة 08:00-18:00 تحتوي عشر خانات ساعية، تبدأ آخرها 17:00. النموذج لا يصف تفاصيل التشغيل بالدقائق أو تغير الاستهلاك داخل الساعة.')
    g.end()
    # 11 / Power
    g.title('الطاقة الشمسية والتكلفة','افصل القدرة عن الطاقة وعن جودة الجدول','10 / Power and cost')
    g.table(['المؤشر','الوحدة','المعنى'],[['Grid','kW','حد قدرة الشبكة المتاح لكل ساعة.'],['Peak demand','kW','أعلى حمل مجدول خلال الوردية.'],['Energy use','kWh','مجموع الاستهلاك عبر خانات الساعة.'],['Energy cost','EGP','الطاقة في كل ساعة مضروبة في تعريفة تلك الساعة.'],['Solar dispatch','kW','إضافة إنتاج شمسي حسب ملف الساعات، وليست زيادة ثابتة طوال اليوم.']],[.29,.15,.56],size=10)
    g.control('Solar','فعّل أو أوقف إدخال الطاقة الشمسية في إعادة الجدولة. الإضافة القصوى 35 kW في منتصف اليوم، وتساوي صفرًا عند بداية الوردية وآخر خانة.')
    g.control('Hourly power demand','الأعمدة المجمعة تبين حمل المعدات، والخط المتقطع Available ceiling يبين الحد المتاح. في حالة INFEASIBLE لا يوجد جدول تشغيلي صالح لعرضه كخطة منفذة.')
    g.sub('لماذا قد تزيد تكلفة الخطة الصحيحة؟')
    g.paragraph('في المثال المحفوظ، تكلفة البداية 342 EGP والخطة المراجعة 684 EGP عند 110 kW ومن دون شمس. البداية كانت تُهمل الضاغط والتبريد وقيود التشغيل. المقارنة لا تثبت توفيرًا ماليًا؛ إنها تكشف تكلفة الالتزام الحقيقي بالقواعد.')
    g.note('المحرك يقلل دالة هدف موزونة تجمع تكلفة الطاقة والذروة وبدايات التشغيل والتأخير. الأوزان تجريبية للمثال، وليست تعريفة صناعية معتمدة لكل مصنع.')
    g.end()
    # 12 / Chaos
    g.title('اختبر تغيّر ظروف المصنع','كل إجراء يجمّد حالة جديدة ويعيد الحساب','11 / Scenario changes')
    g.control('Machine B fault','يعزل B في خانات 11:00 و12:00، أي الفترة 11:00-13:00. قد يستطيع المحرك نقل إنتاجه إلى ساعات أخرى، أو يثبت عدم وجود حل مع بقية القيود.')
    g.control('Grid drop to 80 kW','يخفض تخصيص الشبكة إلى 80 kW. قد تظهر حاجة إلى الشمس أو تعديل هدف إنتاج. الزر لا يرفع حدًا سبق تخفيضه.')
    g.control('Severe drop to 65 kW','يختبر هبوطًا أكبر. في السيناريو المراجع ومن دون الشمس، تحتاج C ومعداتها المساعدة إلى قدرة أكبر من المتاح، فتظهر نتيجة INFEASIBLE.')
    g.control('Rush order A +1h','يزيد هدف A ساعة واحدة في كل ضغطة، حتى حدود الأفق. التغييرات تتراكم، لذلك لا تفترض أن إعادة الضغط تعيد الحدث إلى حالته السابقة.')
    g.control('Reset demo','يفتح نافذة توضح ما سيُمسح. Keep this workspace يلغي العملية. التأكيد يعيد المعدات والقدرة إلى البداية ويحذف مراجعات وخطط مساحة العمل الحالية.')
    g.note('قبل مقارنة حدثين بشكل عادل، ابدأ من حالة واحدة معروفة. للتجربة من الصفر، أعد الضبط ثم نفّذ الاكتشاف واعتماد القواعد السبع مجددًا.')
    g.end()
    # 13 / Diagnosis
    g.title('عندما لا توجد خطة ممكنة','INFEASIBLE نتيجة تشغيلية مهمة وليست تعطلًا في الخدمة','12 / Diagnosis and repair')
    g.figure('infeasibility','تعرض بطاقة التشخيص الأهداف المتعارضة وإصلاحًا متاحًا عند إثبات إمكانية تطبيقه.',max_height=245)
    g.paragraph('اقرأ الأهداف أو القواعد المتعارضة المعروضة. حدود القدرة وأوامر الصيانة والأعطال وقيود السلامة تظل حدودًا صلبة أثناء التشخيص؛ لا يقترح النظام تعطيلها للحصول على نتيجة تبدو ناجحة.',size=11,gap=14)
    g.control('Enable site solar dispatch / Apply safe repair','عند ظهور اقتراح الشمس، يكون قد جُرّب على نسخة من الحالة وثبتت إمكانية الحل. تطبيقه يعيد الحساب والفحص ويسجل قرارًا جديدًا.')
    g.control('Defer one batch to night shift','قد يظهر اقتراح بخفض هدف إنتاج ساعة واحدة إذا كان هذا التعديل وحده يحقق خطة ممكنة. يظهر الاقتراح وفق الحالة؛ لا تتوقع نفس الإصلاح في كل تجربة.')
    g.note('إذا لم يظهر إصلاح، فلا يوجد إصلاح منفرد مجرب ضمن الخيارات الحالية. راجع الأهداف مع المهندس أو أعد الضبط. لا تفسر غياب الاقتراح على أنه إذن لتجاوز حد أمان.')
    g.end()
    # 14 / Certificate
    g.title('صدّر سجل القرار','Decision record','13 / Decision evidence')
    g.figure('decision-record','الشهادة ترتبط باللقطة والخطة ونسخ القواعد التي تم اعتمادها.',max_height=195)
    g.table(['العنصر','كيف تقرأه؟'],[['Snapshot hash','بصمة حالة المصنع والقواعد المعتمدة ومراجعاتها عند إنشاء الخطة.'],['Plan hash','بصمة نتيجة الجدولة المرتبطة بتلك الحالة.'],['Independent runtime shield','عدد الفحوص والمخالفات ضد القيود المعتمدة.'],['Plant rules','نتيجة المقارنة مع القواعد المرجعية المعروفة في المثال.'],['Approved evidence','القواعد ومصادرها وصفحاتها واقتباساتها وبيانات المراجعة.']],[.37,.63],size=9.8)
    g.control('Download JSON certificate','نزّل ملف JSON وأرفقه بتقرير التجربة. بعد تغيير الظروف أو الموافقات، صدّر شهادة التشغيل الجديد بدل إعادة استخدام ملف أقدم.')
    g.note('SHA-256 يربط المحتوى ببصمته؛ ليس توقيعًا رقميًا لهوية مهندس. الشهادة تثبت الفحوص على النموذج والحالة المعلنة، ولا تُعد اعتماد سلامة لمصنع حقيقي.')
    g.end()
    # 15 / Benchmark
    g.title('افهم المقارنة قبل نشر أرقامها','Benchmark lab','14 / Measured comparison')
    g.figure('benchmark-lab','Run benchmark يشغّل مجموعة أمثلة مستقلة عن تغييرات الوردية الحالية.',max_height=208)
    g.paragraph('التقييم الحالي Replay اصطناعي: 6 قواعد نظيفة و12 حالة مضللة. المسارات الأربعة تحصل على نفس الأدلة. موافقات المهندس في مسار GRAO محاكاة معلنة مبنية على تصنيف الأمثلة.',size=10.5,gap=12)
    g.table(['المقياس','معناه'],[['Precision','نسبة المقبول الصحيح من كل القواعد المقبولة.'],['Recall','نسبة القواعد الصحيحة التي تم التقاطها.'],['Trap rejection','نسبة الحالات المضللة التي لم تُقبل.'],['Unapproved safety rules','عدد قواعد السلامة التي دخلت دون موافقة مهندس.'],['Executable','هل خرج جدول يمكن التحقق من تنفيذه ضمن النموذج؟'],['Plant rule violations','عدد مخالفات القواعد المرجعية؛ No plan لا تعني صفر مخالفات.']],[.35,.65],size=9.5)
    g.note('Single Extractor هنا بديل حتمي لمسار استخراج منفرد دون بوابات المراجعة، وليس اختبار جودة لنموذج لغوي حي. نجاح 18 مثالًا لا يثبت نفس الدقة على أي ملفات جديدة.')
    g.end()
    # 16 / Providers
    g.title('Replay والتشغيل اللغوي الحي','إعدادات لمن يشغّل الخدمة','15 / Extraction modes')
    g.table(['الوضع','ما الذي يحدث؟'],[['replay','استخراج محافظ من صيغ مدعومة، من دون استدعاء نموذج لغوي.'],['gemini','يستخدم Reader مزود Google بالموديل المضبوط في الإعدادات.'],['groq','يستخدم Reader واجهة Groq والموديل المضبوط.'],['ollama','يرسل Reader إلى خادم Ollama المحلي إذا كان متاحًا.'],['auto','يحاول المزودات المهيأة والخادم المحلي، ثم يعود إلى Replay إذا تعذر استخدامها.']],[.22,.78],size=10)
    g.sub('المتغيرات الأساسية')
    for label,text in [('GRAO_LLM_MODE','اختر auto أو replay أو اسم مزود محدد داخل backend/.env.'),('GEMINI_API_KEY / GROQ_API_KEY','ضع مفتاحك في ملف البيئة المحلي، ثم أعد تشغيل Backend. لا ترفع المفاتيح إلى GitHub.'),('OLLAMA_BASE_URL / OLLAMA_MODEL','العنوان الافتراضي http://localhost:11434. يجب تشغيل Ollama وتوفير الموديل المختار قبل الاعتماد عليه.')]:g.control(label,text)
    g.note('في الوضع الحي يُرسل نص المستندات وبيانات المعدات إلى المزود المهيأ للاستخراج. استخدم بيانات مسموحًا لك بمشاركتها معه. Connected تعني اتصال أحداث الواجهة بالخدمة، ولا تعني أن نموذجًا لغويًا يعمل.')
    g.end()
    # 17 / Setup
    g.title('تشغيل نسخة جديدة على Windows','للمطور أو مسؤول التجربة','16 / Local setup')
    g.paragraph('تحتاج Python 3.13 وNode.js 22 أو أحدث. تنزيل المستودع الخاص يتطلب صلاحية على GitHub. تنفيذ الأوامر يكون من جذر المشروع إلا عند توضيح غير ذلك.',size=11,gap=14)
    for label,text in [('git clone https://github.com/MohamedO6/grao-discovery.git','ثم افتح المجلد الناتج: cd grao-discovery.'),('python -m venv backend/.venv','أنشئ بيئة Python الخاصة بالمشروع.'),('backend/.venv/Scripts/python.exe -m pip install -r backend/requirements-lock.txt','ثبت النسخ المستخدمة في الاختبارات. انسخ backend/.env.example إلى backend/.env فقط إن لم يكن الملف موجودًا بالفعل.'),('cd frontend\nnpm ci\ncd ..','نفّذ الأوامر الثلاثة بالترتيب لتثبيت حزم الواجهة من ملف القفل.'),('.\\scripts\\start-demo.ps1','ابدأ الخدمتين. افتح http://127.0.0.1:3000. وثائق الواجهة البرمجية متاحة على http://127.0.0.1:8000/docs.'),('.\\scripts\\stop-demo.ps1','أوقف عمليات التشغيل التي بدأها السكربت. إذا شغلت الخدمات يدويًا، أوقفها من الطرفيات التي بدأتها.')]:g.control(label,text)
    g.note('التثبيت الأول وبناء الخطوط قد يحتاجان إنترنت. بعد تجهيز الملفات المطلوبة يمكن تشغيل سيناريو Replay محليًا. الحالة تحفظ في SQLite وتبقى بعد إعادة تشغيل الخدمة ما لم تستخدم Reset demo.')
    g.end()
    # 18 / Troubleshooting
    g.title('حل المشكلات الشائعة','ابدأ بالسبب الأقرب، ثم أعد الإجراء','17 / Troubleshooting')
    g.table(['المشكلة','الإجراء المقترح'],[
      ['الواجهة لا تتصل','تأكد من تشغيل Backend على 8000 والواجهة على 3000. استخدم Retry connection بعد إصلاح السبب.'],
      ['المنفذ مستخدم بالفعل','تحقق من وجود نسخة تعمل مسبقًا. أوقف النسخة المعروفة لك قبل بدء نسخة ثانية؛ لا توقف عمليات غير مرتبطة بالمشروع.'],
      ['فشل رفع PDF','راجع حجم الملف وعدد صفحاته، وأنه غير مشفر وفيه نص قابل للاستخراج. ملفات المسح الضوئي تحتاج OCR خارجيًا.'],
      ['Approve معطل','راجع نتيجة التدقيق ونوع القاعدة، وتأكد من كتابة اسم المراجع. القاعدة الغامضة أو المرفوضة لا تُعتمد بتغيير حالتها فقط.'],
      ['لا يظهر نص الاقتباس المتوقع','افتح رقم الصفحة من رابط القاعدة. تأكد أنك تنظر إلى المستند والنسخة الصحيحين.'],
      ['النتيجة INFEASIBLE','هذه نتيجة مثبتة للنموذج الحالي. افتح التشخيص والإصلاحات المتاحة بدل إعادة الضغط على Solve بلا تغيير.'],
      ['ما زال Replay ظاهرًا','تحقق من إعداد المزود والخادم أو المفتاح، وأعد تشغيل Backend. العودة إلى Replay قد تحدث عند فشل الاتصال أو رفض الاستجابة.'],
      ['النتيجة تختلف بين تجربتين','قد تكون أضفت عطلًا أو طلبًا عاجلًا أو غيّرت الشمس والقدرة. راجع Snapshot الحالي أو ابدأ من Reset demo.'],
    ],[.32,.68],size=10)
    g.note('رسالة فشل الإجراء لا تعني أن زر الموافقة تجاوز القواعد أو أن كل خطة أصبحت صالحة. راجع الحالة المعروضة وسجل القرار الحالي بعد أي محاولة غير مكتملة.')
    g.end()
    # 19 / Onboarding test
    g.title('خطة تجربة للمستخدمين الجدد','استخدمها كقائمة قبول أثناء جلسة الاختبار','18 / First-user checklist')
    g.table(['المهمة','النتيجة التي ينبغي ملاحظتها'],[
      ['ابدأ من Reset demo','6 معدات، قدرة شبكة 110 kW، شمس متوقفة، ولا توجد قواعد مكتشفة.'],
      ['افتح Starting plan','حل رياضي OPTIMAL، لكن 6 مخالفات لقواعد المصنع في هذا المثال.'],
      ['شغّل Run discovery','11 مرشحًا: 7 للمراجعة، 3 مرفوضة، 1 يحتاج توضيحًا.'],
      ['افتح مصدر قاعدة','الانتقال إلى الصفحة الصحيحة وظهور الاقتباس المميز.'],
      ['اعتمد القواعد السبع','الجدول يحقق القواعد المرجعية؛ المعتاد 27 فحصًا مستقلًا ناجحًا.'],
      ['اخفض الشبكة إلى 65 kW','تظهر INFEASIBLE مع الشمس متوقفة والقواعد السبع معتمدة.'],
      ['طبّق إصلاح الشمس المتاح','تظهر خطة قابلة للتحقق ضمن القدرة المتاحة وقيود السلامة.'],
      ['صدّر JSON وشغّل المقارنة','نزول الملف، وظهور النتائج والمنهجية الخاصة بالأمثلة الاصطناعية.'],
      ['جرّب الموبايل والكيبورد','القائمة تفتح وتغلق، التركيز يعود لمكانه، ويمكن التحكم في الوقت دون سحب.'],
    ],[.39,.61],size=10)
    g.sub('كيف تسجل ملاحظة مفيدة؟')
    g.paragraph('اكتب الشاشة، والخطوات التي نفذتها، وما توقعت حدوثه، وما ظهر بالفعل. أرفق لقطة شاشة وبصمة Snapshot عند الحاجة. لا ترفق مفاتيح API أو مستندات خاصة بلا إذن.',size=11,gap=4)
    g.end()
    # 20 / Glossary and limits
    g.title('مرجع سريع وحدود النظام','احتفظ بهذه الصفحة أثناء أول تجربة','19 / Reference')
    g.table(['المصطلح','التفسير'],[
      ['Snapshot','حالة مجمدة للمعدات والقدرة والشمس ونسخ القواعد المعتمدة وقت الحساب.'],
      ['OPTIMAL','أفضل حل مثبت لدالة الهدف داخل النموذج والقيود المعلنة.'],
      ['FEASIBLE','حل يحقق القيود؛ لم تُثبت أفضليته على كل الحلول.'],
      ['INFEASIBLE','ثبت عدم وجود حل يحقق القيود الحالية.'],
      ['UNKNOWN','انتهى البحث أو حده الزمني قبل الوصول إلى نتيجة حاسمة.'],
      ['Pending / Needs review','قاعدة تنتظر قرار المراجع؛ لا تصل إلى المحرك.'],
      ['Quarantined / Needs clarity','قاعدة محجوزة لعدم وضوحها أو لنتيجة تدقيق تحتاج مراجعة.'],
      ['Oracle / Plant rules','قواعد مرجعية كتبها المهندس للمثال، للمقارنة المستقلة مع الجدول.'],
    ],[.38,.62],size=10)
    g.sub('ما الذي يضمنه هذا الديمو؟')
    g.paragraph('يستخدم OR-Tools CP-SAT للجدولة، ومدقق Python مستقلًا للتحقق من القيود. أفق المثال عشر ساعات ودقة الزمن ساعة. لا يشمل كل فيزياء المعدات أو كل لغة محتملة في مستندات جديدة. اسم المراجع ليس هوية مصادقة، وبصمات الملفات ليست شهادة سلامة ميدانية.',size=10.5,gap=12)
    g.text('Repository: github.com/MohamedO6/grao-discovery',M,g.y,9,'Guide',BLUE,False)
    g.pdf.linkURL('https://github.com/MohamedO6/grao-discovery',(M,g.y-3,W-M,g.y+12),relative=0)
    g.y-=23
    g.note('الخطوة العملية التالية: أعطِ المستخدم هذا الدليل، واطلب منه تنفيذ قائمة ص 19 دون شرح شفهي. راقب أماكن التوقف، ثم حسّن المسار بناءً على ما حدث فعلًا.')
    g.end()
    g.pdf.save()
    public=ROOT/'frontend/public/grao-user-guide-ar.pdf'
    public.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(OUT,public)
    print(json.dumps({'pages':g.page,'output':str(OUT),'public':str(public),'bytes':OUT.stat().st_size},ensure_ascii=False))


if __name__=='__main__':build()
