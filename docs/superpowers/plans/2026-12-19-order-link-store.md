# خطة تنفيذ: رابط طلب الزبون بشكل متجر

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** واجهة متجر جديدة لصفحة الطلب `/o/<token>` بنفس المنطق ونفس الخادم، تُجرَّب أولًا بـ `?ui=new` ثم تصير الافتراضية.

**Architecture:** الصفحة الحالية `admin-web/public/order.html` ملف واحد: CSS ثم HTML قليل ثم IIFE فيها طبقة بيانات وتسعير (`call`، `pricedLines`، `totals`، `minState`، `offerState`…) وطبقة رسم (`render`، `shopView`، `cardHtml`…). ننسخها إلى `order-store.html`، ونُبقي طبقة البيانات والتسعير **حرفيًا كما هي**، ونعيد كتابة CSS وطبقة الرسم فقط. نحمي ذلك باختبارات Playwright تُكتب أولًا على الصفحة القديمة، ثم تُشغَّل على الجديدة.

**Tech Stack:** HTML وCSS وJavaScript عادي (ES5 كما في الملف، بلا مكتبات وبلا خطوة بناء)، و`@playwright/test` للاختبارات، وFirebase Hosting.

**Spec:** `docs/superpowers/specs/2026-12-19-order-link-store-design.md` (في ريبو `golden-chips/sales`). **الكود في ريبو آخر:** `goldenchips/van-sales-app`، وكل المسارات أدناه نسبةً إليه.

## Global Constraints

- لا تغيير في `functions/` ولا في مدخلات ومخرجات `orderPortal*`.
- لا `confirm()` ولا `alert()` ولا `prompt()` (متصفح واتساب الداخلي).
- الدوال التالية تُنسخ إلى `order-store.html` **بلا أي تعديل**: `call`، `inPool`، `offersFor`، `offerById`، `productById`، `bundleMin`، `poolQty`، `giftUnits`، `poolOf`، `pricedLines`، `offerState`، `badgeOf`، `totals`، `minState`، `saveCart`، `loadCart`، `readReceiptFile`، `compressImage`، `submit` (عدا سطور الرسم داخلها)، `reload`.
- الألوان: `--brown:#6b3410`، `--brown2:#8a4a1f`، `--gold:#d9b77a`، `--cream:#fbf6f0`، `--bg:#f6f1ec`. الخط: Cairo. لا وضع داكن.
- عرض الجوال من 360 إلى 430 أولًا. شبكة الأصناف بطاقتان في السطر تحت 600px، وأربع فوق 900px.
- صور الأصناف: `p.img` في البطاقة مع `loading="lazy"`، و`p.hq` في نافذة التفاصيل فقط.
- نصوص الواجهة بالعربية الفصحى المبسطة كما في الصفحة الحالية. المبالغ بـ `money()` ثم « د.ل».
- لا يُرسل شيء للزبائن بسبب هذا العمل.

## Review Focus

1. **صنف بلا صورة** (`img` فارغ): البطاقة تعرض أيقونة القسم ولا تنكسر. اختبار في المهمة 5.
2. **زبون تحت الحد الأدنى وعنده طلب قائم** (`D.addOn`): لا يُمنع من الإرسال، والتلميح لا يقول «باقي للحد الأدنى». اختبار في المهمة 6.
3. **فتح الصفحة بطلب ينتظر تأكيد الزبون** (`awaiting`): تفتح على «طلباتي» كما اليوم، والتنبيه في الأعلى. اختبار في المهمة 3.
4. **زر الرجوع في الجوال والنافذة مفتوحة:** يغلق النافذة ولا يغادر الصفحة. اختبار في المهمة 5.
5. **تعديل كمية في منتصف قائمة طويلة:** لا ترجع الصفحة لأولها. اختبار في المهمة 5.

---

### Task 1: اختبارات تحمي سلوك الصفحة الحالية

**Files:**
- Create: `admin-web/tests/order/portal-fixture.js`
- Create: `admin-web/tests/order/harness.js`
- Create: `admin-web/tests/order/behaviour.spec.js`
- Create: `admin-web/playwright.config.js`
- Modify: `admin-web/package.json` (devDependency `@playwright/test`، وscript `"test:order": "playwright test tests/order"`)

**Interfaces:**
- Produces: `basePortal(overrides?: object) => PortalData` (بيانات وهمية بشكل رد `orderPortalGet`، من `functions/orderPortal.js` السطور 489 إلى 556).
- Produces: `openOrderPage(page, { file?: "order.html"|"order-store.html", query?: string, data?: PortalData, submitResult?: object }) => Promise<{ calls: Array<{ name: string, data: object }> }>`. تفتح `file://.../admin-web/public/<file>?t=test<query>`، وتعترض `https://us-central1-aldofani-pos.cloudfunctions.net/*` وترد `{ result: ... }`، وتمنع خطوط Google، وتسجّل كل نداء في `calls`.
- Produces: الملف المستهدف يُختار بمتغير البيئة `ORDER_PAGE` (الافتراضي `order.html`)، حتى تُشغَّل الاختبارات نفسها على الصفحتين.

`basePortal()` يحتوي على الأقل: قسمين؛ وخمسة أصناف (واحد `isNew`، وواحد `available:false` مع `note:"قريبًا"`، وواحد `minExempt`، وواحد `img:""`)؛ وعرض `percent` وعرض `free_units` (`buyQty:6, freeQty:1`) وعرض `bundle` بهدية (`bundleMinQty:10`)؛ وباقة واحدة؛ و`minTotal:300`؛ و`lastOrder` بصنفين؛ و`orders:[]`؛ و`brand.name:"الدوفاني"`؛ و`customer.name:"محل النور"`.

- [ ] **Step 1: اكتب الاختبارات** (كل اختبار يستعمل `openOrderPage`)
  - `يفتح ويعرض اسم الزبون والأصناف`: النص «محل النور» ظاهر، وعدد بطاقات الأصناف المتاحة 4.
  - `رابط بلا رمز يعرض رسالة رابط غير مكتمل`: فتح بلا `t` ← «رابط غير مكتمل».
  - `إضافة 6 من صنف عرض 6+1 تُدخل 1 مجانًا في السلة`: افتح السلة ← سطر «مجانًا» بكمية 1.
  - `تحت الحد الأدنى لا يُرسل الطلب`: سلة بـ 100 د.ل ← زر الإرسال لا ينادي `orderPortalSubmit`.
  - `الإرسال يرسل نفس الحمولة`: سلة {p1:6, p2:2}، دفع نقدًا، ملاحظة «بعد العصر» ← `calls` فيه `orderPortalSubmit` بـ `{ token:"test", items:[{productId:"p1",qty:6},{productId:"p2",qty:2}], paymentMethod:"cash", note:"بعد العصر" }`.
  - `السلة تبقى بعد إعادة التحميل`: أضف ثم `page.reload()` ← نفس العدد في شريط السلة.
  - `صنف قريبًا يعرض أبلغني عند التوفر` ← الضغط ينادي `orderPortalNotifyMe`.
  - `اطلب نفس آخر طلبية يملأ السلة بأصناف lastOrder`.
  - `طلب ينتظر التأكيد يفتح على طلباتي`: `orders:[{…awaiting:true, status:"awaiting_customer"}]` ← تبويب الطلبات نشط.
  - `وضع الإدارة ?ps= لا يعرض الحساب`: `staff:{name:"أحمد"}` ← لا «حسابي».
  - `الإلغاء بنافذة داخل الصفحة`: طلب `canCancel` ← نافذة داخل الصفحة، ثم `orderPortalCancel`. ونتحقق أن `page.on("dialog")` لم يُستدعَ.
  - `الفروع تظهر ولكل فرع رابطه`: `branches` بفرعين ← رابطان، والفرع الحالي عليه `.on`.
  - `تعديل الشركة يظهر ما أُضيف وما أُزيل`: طلب `revised:true` مع `changes` ← النصوص ظاهرة.
  - `تغيير طريقة الدفع`: طلب `canChangePayment:true` ← الزر يفتح نافذة، والاختيار ينادي `orderPortalChangePayment`.
  - `رفع إيصال الحوالة`: طلب `needsReceipt:true` ← اختيار ملف صورة ينادي `orderPortalUploadReceipt`.
  - `طلب صورة المحل وموقعه`: `customer.photoRequested` و`locationRequested` ← الزران ظاهران.
  - `الباقة الجاهزة تضع أصنافها في السلة`.
  - اختر المحددات (selectors) بالنص الظاهر أو بـ `data-*` الموجودة في الصفحة، لا بأسماء الأصناف الداخلية، حتى تصلح للصفحتين.

- [ ] **Step 2: شغّلها على الصفحة الحالية**
  Run: `cd admin-web && npm i && npx playwright test tests/order`
  Expected: كلها PASS. هذه اختبارات توصيف (characterization): أي فشل هنا خطأ في الاختبار، لا في الصفحة، فأصلح الاختبار.

- [ ] **Step 3: Commit**
  `git add admin-web/tests/order admin-web/playwright.config.js admin-web/package.json admin-web/package-lock.json && git commit -m "اختبارات تحمي سلوك صفحة طلب الزبون"`

### Task 2: صفحة المتجر للتجربة ومفتاح `?ui=new`

**Files:**
- Create: `admin-web/public/order-store.html` (نسخة مطابقة من `order.html` في هذه المهمة)
- Modify: `admin-web/public/order.html` (سطور قليلة في أول السكربت)
- Modify: `firebase.json` (رأسَا `Permissions-Policy` و`Cache-Control` لـ `/order-store.html` كما لـ `/order.html`)
- Test: `admin-web/tests/order/switch.spec.js`

**Interfaces:**
- Produces: `/o/<token>?ui=new` ← `location.replace("/order-store.html?t=<token>&ui=new" + باقي الاستعلام)`. و`?ps=` يمر كما هو.

- [ ] **Step 1: اكتب الاختبار** `?ui=new يحوّل إلى order-store.html ويحفظ t وps`: افتح `order.html?t=abc&ui=new` ← العنوان النهائي ينتهي بـ `order-store.html?t=abc&ui=new`. وبلا `ui` تبقى الصفحة كما هي.
- [ ] **Step 2: شغّله** ← FAIL.
- [ ] **Step 3: أضف التحويل في أول IIFE في `order.html`**، وانسخ الملف إلى `order-store.html` واحذف منه سطر التحويل، وعدّل `firebase.json`.
- [ ] **Step 4: شغّل الكل على الصفحتين**
  Run: `npx playwright test tests/order && ORDER_PAGE=order-store.html npx playwright test tests/order`
  Expected: PASS في المرتين.
- [ ] **Step 5: Commit** `"صفحة المتجر للتجربة خلف ?ui=new"`

### Task 3: الهوية الجديدة والترويسة وبطاقة التنبيهات

**Files:**
- Modify: `admin-web/public/order-store.html` (CSS، و`header`، و`branchesBar`، وأول `shopView`)
- Test: `admin-web/tests/order/store.spec.js` (اختبارات خاصة بالمتجر، تُشغَّل على `order-store.html` فقط)

**Interfaces:**
- Produces: `alertsHtml() => string`. عنصر واحد `.alerts`، وفيه `.alert[data-kind]` بهذا الترتيب: `awaiting` (طلب ينتظر تأكيدك)، ثم `receipt` (إيصال حوالة ناقص من `D.pendingTransfers`)، ثم `addon` (`D.addOn`)، ثم `photo`، ثم `location`. وفي وضع الإدارة يرجع `""`.

- [ ] **Step 1: اختبارات**
  - `التنبيهات في بطاقة واحدة بالترتيب`: بيانات فيها awaiting وإيصال وaddOn ← `.alert` ثلاثة، وأول `data-kind` هو `awaiting`.
  - `وضع الإدارة بلا تنبيهات` ← لا `.alerts`.
  - `الترويسة تعرض التحية باسم الزبون وارتفاعها أقل من 200px على 390px`.
- [ ] **Step 2: شغّلها** ← FAIL.
- [ ] **Step 3: نفّذ** متغيرات CSS من القيود العامة، واسترشد بمهارة **design-systems** في المسافات والظلال وشكل البطاقات (الأسلوب فقط، لا هوية علامة أخرى)، وترويسة مضغوطة (الشعاران والاسم في سطر، والتحية تحته)، و`alertsHtml()` بدل الأشرطة المتفرقة في `shopView` و`render`. الأزرار داخل كل تنبيه تبقى بنفس `data-*` الحالية (مثل `data-view="orders"`) حتى يعمل `bindApp` كما هو.
- [ ] **Step 4: شغّل** `ORDER_PAGE=order-store.html npx playwright test tests/order` ← PASS (السلوك والمتجر معًا).
- [ ] **Step 5: Commit** `"المتجر: الهوية والترويسة وبطاقة التنبيهات"`

### Task 4: شريط العروض والبحث ومربعات الأقسام

**Files:**
- Modify: `admin-web/public/order-store.html` (`shopView`، `offersHtml`، `startPkgCarousel`، `listHtml`، و`bindApp` للأقسام)
- Test: `admin-web/tests/order/store.spec.js`

**Interfaces:**
- Produces: `categoryTiles() => Array<{ key: string, label: string, img: string }>`. كل قسم من `D.categories`، والصورة `img` أول صنف متاح فيه له صورة، وإلا `""`. ويُضاف في الأول `{ key: "__new", label: "🆕 جديد" }` إن وُجد صنف `isNew` متاح.
- Produces: `activeCat === "__new"` يعرض الأصناف الجديدة فقط في `listHtml`.

- [ ] **Step 1: اختبارات**
  - `مربعات الأقسام = الأقسام + جديد`: مع `basePortal()` ← 3 مربعات `[data-cat]`، وأولها «جديد».
  - `الضغط على قسم يصفّي الأصناف`، والضغط عليه مرة ثانية يلغي التصفية.
  - `مربع قسم بلا صور يعرض أيقونة لا صورة مكسورة`.
  - `البحث يبقى ظاهرًا بعد التمرير` (`position: sticky`، وأعلى العنصر ≥ 0 بعد `scrollTo(0, 2000)`).
  - `الضغط على بطاقة عرض يضيف للسلة` (سلوك اليوم، بالتصميم الجديد).
- [ ] **Step 2: شغّل** ← FAIL.
- [ ] **Step 3: نفّذ** شريط عروض وباقات واحدًا بالصور، يمرّ آليًا بنفس `startPkgCarousel`، ومربعات أقسام أفقية قابلة للتمرير، والبحث ثابتًا مع المربعات.
- [ ] **Step 4: شغّل الكل على `order-store.html`** ← PASS.
- [ ] **Step 5: Commit** `"المتجر: العروض والبحث والأقسام"`

### Task 5: بطاقات الأصناف ونافذة تفاصيل الصنف

**Files:**
- Modify: `admin-web/public/order-store.html` (`cardHtml`، `soonCardHtml`، `refreshCard`، `setQty`، `bindApp`، وCSS الشبكة)
- Test: `admin-web/tests/order/store.spec.js`

**Interfaces:**
- Consumes: `setQty(id, qty)` و`refreshCard(id)` كما في الصفحة.
- Produces: `openProduct(id: string) => void`. يفتح `showSheet` بصورة `p.hq`، والاسم والسعر والوحدة (`p.pack`)، وكل عرض من `offersFor(id)` مع `badgeOf(o)` ونص `offerState(o).text`، وعداد. يُفتح بالضغط على صورة البطاقة (`[data-open]`).

- [ ] **Step 1: اختبارات**
  - `زر أضف يصير عدادًا`: ضغطة «أضف» ← يظهر `− 1 +`، و`+` يجعلها 2، و`−` حتى 0 يرجع «أضف».
  - `صنف بلا صورة يعرض أيقونة` (Review Focus 1).
  - `صنف قريبًا باهت وبلا عداد، ومعه أبلغني عند التوفر`.
  - `شارات جديد وعرض ومعفى تظهر على البطاقات المناسبة`.
  - `نافذة الصنف تعرض حالة العرض`: ضع 4 من صنف في عرض التشكيلة (10) ← النافذة فيها «باقي 6».
  - `زر الرجوع يغلق النافذة` (Review Focus 4): افتح النافذة ثم `page.goBack()` ← النافذة مغلقة، والعنوان ما زال `order-store.html`.
  - `تعديل كمية في منتصف القائمة لا يغيّر موضع التمرير` (Review Focus 5): مرّر إلى البطاقة العاشرة (أضف أصنافًا للبيانات)، واضغط `+` ← `scrollY` لم يتغير بأكثر من 5px.
  - `الشبكة بطاقتان في السطر على 390px وأربع على 1200px`.
- [ ] **Step 2: شغّل** ← FAIL.
- [ ] **Step 3: نفّذ** البطاقة: صورة مربعة `loading="lazy"`، والاسم سطران كحد أقصى، والسعر، والشارات، والزر/العداد. `refreshCard` يحدّث البطاقة وحدها ولا يعيد رسم القائمة.
- [ ] **Step 4: شغّل الكل** ← PASS.
- [ ] **Step 5: Commit** `"المتجر: بطاقات الأصناف ونافذة الصنف"`

### Task 6: شريط السلة وإتمام الطلب وشاشة النجاح

**Files:**
- Modify: `admin-web/public/order-store.html` (`renderCartBar`، `openCart`، وجزء الرسم في `submit`)
- Test: `admin-web/tests/order/store.spec.js`

**Interfaces:**
- Consumes: `totals()`، `minState(t)`، `offerState(o)`، `poolQty(o)`، `bundleMin(o)`.
- Produces: `cartHint(t) => { kind: "min", need: number } | { kind: "offer", name: string, left: number } | null`. الأولوية: إن كان `minState(t).ok === false` ← `min`. وإلا أقرب عرض `bundle` فيه `poolQty > 0` ولم يُستوفَ (أقل `left = bundleMin - poolQty`) ← `offer`. وإلا `null`.

- [ ] **Step 1: اختبارات**
  - `الشريط يعرض باقي للحد الأدنى`: سلة 230 د.ل و`minTotal:300` ← «باقي 70.00 د.ل للحد الأدنى».
  - `مع طلب قائم لا تلميح للحد الأدنى` (Review Focus 2): `addOn` موجود وسلة 100 ← لا «للحد الأدنى»، والإرسال ينادي `orderPortalSubmit`.
  - `الشريط يعرض أقرب هدية`: سلة فوق الحد، و4 من صنف في التشكيلة ← «باقي 6 لـ <اسم العرض>».
  - `تحت الحد الزر الأساسي أضف أصنافًا ويغلق السلة`.
  - `الآجل يظهر فقط لمن له سقف` (`credit` بسقف مقابل بلا سقف).
  - `شاشة النجاح تعرض رقم الطلب`: `submitResult:{ ok:true, orderNo:"1042", draftNo:"1042", total:330, paymentMethod:"cash", approved:false }` ← «1042» ظاهر، والسلة فارغة.
  - `الحوالة تعرض الحسابات وزر رفع الإيصال بعد الإرسال`.
- [ ] **Step 2: شغّل** ← FAIL.
- [ ] **Step 3: نفّذ** شريط سلة ثابتًا (العدد والمجموع وسطر التلميح)، وشاشة إتمام واحدة (الأسطر مع العداد، والهدايا، والخصم، والمجموع، والدفع، والملاحظة، والزر)، وشاشة نجاح فيها رقم الطلب وما يحدث بعده («تراجع الإدارة طلبكم وتبلغكم بموعد التوصيل على واتساب»). فرع `STAFF` في `submit` يبقى كما هو.
- [ ] **Step 4: شغّل الكل** ← PASS.
- [ ] **Step 5: Commit** `"المتجر: السلة وإتمام الطلب"`

### Task 7: طلباتي ومسار مراحل الطلب

**Files:**
- Modify: `admin-web/public/order-store.html` (`ordersView`)
- Test: `admin-web/tests/order/store.spec.js`

**Interfaces:**
- Produces: `orderStage(o) => { steps: Array<{ label: string, state: "done"|"now"|"todo" }> } | null`. المراحل الأربع: «استلمنا» ← «اعتمدنا» ← «تحدد الموعد» (أو «جاهز للاستلام» إن كان `o.pickup`) ← «سُلّم». التحويل:
  - `requested` ← الأولى `now`.
  - `pending` بلا `deliveryAt` ← الثانية `now`.
  - `pending` مع `deliveryAt` ← الثالثة `now`، ومعها التاريخ بـ `dayLabel`.
  - `fulfilled` ← الأربع `done`.
  - `awaiting_customer` و`rejected` و`cancelled` و`reserved` و`merged` ← `null`، وتبقى شارة الحالة الحالية (`statusLabel`) كما اليوم.

  **ملاحظة:** الوثيقة قالت «في الرحلة»، لكن الخادم لا يرسل للصفحة حالة الرحلة، والقيد يمنع تغييره. فالمرحلة الثالثة «تحدد الموعد»، وهي من `deliveryAt`.

- [ ] **Step 1: اختبارات** لكل حالة أعلاه، تتحقق من عدد `.step.done` و`.step.now`. واختبار `pending مع pickup` ← «جاهز للاستلام».
- [ ] **Step 2: شغّل** ← FAIL.
- [ ] **Step 3: نفّذ** المسار في بطاقة كل طلب فوق الأصناف. بطاقة الحساب والأزرار الأخرى (تأكيد، إلغاء، تغيير الدفع، الإيصال، التعديلات، الحجز) تبقى بنفس `data-*`.
- [ ] **Step 4: شغّل الكل** ← PASS.
- [ ] **Step 5: Commit** `"المتجر: مسار مراحل الطلب"`

### Task 8: فحص التسليم، ولقطات الشاشة، ونشر التجربة

**Files:**
- Create: `admin-web/tests/order/screens.spec.js` (لقطات فقط، تُحفظ في `admin-web/test-results/order-screens/`)

- [ ] **Step 1: لقطات** للمتجر على 390×844 و1280×800: الرئيسية، ونافذة صنف، والسلة تحت الحد، والسلة جاهزة، وشاشة النجاح، وطلباتي بالمسار. بمقياس `deviceScaleFactor: 2`.
- [ ] **Step 2: شغّل كل شيء على الصفحتين**
  Run: `npx playwright test tests/order && ORDER_PAGE=order-store.html npx playwright test tests/order`
  Expected: كل الاختبارات PASS، وقائمة القسم 6 في الوثيقة كلها مغطاة باختبار.
- [ ] **Step 3: مطابقة المجموع:** شغّل `behaviour.spec.js` بسلات مختلفة على الصفحتين، وقارن حمولة `orderPortalSubmit` ونص المجموع ← متطابقة.
- [ ] **Step 4: Commit** `"المتجر: لقطات وفحص التسليم"`
- [ ] **Step 5: النشر للتجربة (بإذن المالك):** `cd admin-web && npm run build && firebase deploy --only hosting`. ثم يفتح المالك رابط زبون تجريبي مع `?ui=new` من جوال حقيقي داخل واتساب. **لا نشر بلا موافقة صريحة.**

### Task 9: جعل المتجر الافتراضي (بعد موافقة المالك على التجربة فقط)

**Files:**
- Modify: `admin-web/public/order.html` ← يصير محتوى `order-store.html`
- Create: `admin-web/public/order-old.html` ← الصفحة القديمة
- Delete: `admin-web/public/order-store.html`
- Modify: `firebase.json` (رؤوس `order-old.html`)
- Modify: `admin-web/tests/order/switch.spec.js`

- [ ] **Step 1: اختبار** `?ui=old يحوّل إلى order-old.html ويحفظ t وps`، و`?ui=new` يبقى في `order.html` بلا تحويل (روابط التجربة القديمة تعمل).
- [ ] **Step 2: شغّل** ← FAIL.
- [ ] **Step 3: نفّذ** التبديل.
- [ ] **Step 4: شغّل الكل**: `npx playwright test tests/order` ← PASS، و`ORDER_PAGE=order-old.html` لاختبارات السلوك ← PASS.
- [ ] **Step 5: Commit** `"المتجر هو الافتراضي، والقديمة خلف ?ui=old"`، ثم النشر بإذن المالك. وبعد أسبوعين مهمة منفصلة تحذف `order-old.html`.
