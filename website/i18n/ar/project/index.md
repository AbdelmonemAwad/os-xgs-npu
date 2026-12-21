---
title: عن المشروع
source: website/pages/project/index.md
source_reviewed: 2026-10-25
---

# المشروع

*ترجمة صفحة [Project](/project/). النص الإنجليزي هو المرجع إن اختلفا.*

**os-xgs-npu** مشروع شخص واحد، يُعمل عليه علناً: وحدتا نواة لـ FreeBSD، ‏`npuep` للمعالج المساعد
ARMADA و`octep` لـ OCTEON TX، وإضافة OPNsense من حولهما. والإضافات التي بجانبه كلٌّ منها في مستودع خاص،
وكلٌّ منها يُثبَّت وحده.

<div class="grid cards" markdown>

-   :material-chip: **[os-xgs-npu](https://github.com/AbdelmonemAwad/os-xgs-npu)**

    ---

    المُشغِّلات والإضافة: المنافذ الأمامية، وتمرير الاتصالات وIPsec بالعتاد، وقسم XGS في القائمة،
    والتحديثات وبلاغات المشكلات.

-   :material-package-variant: **[xgs-image-builder](https://github.com/AbdelmonemAwad/xgs-image-builder)**

    ---

    صورة OPNsense لجهاز Sophos XGS فيها المُشغِّلات والإضافات التي [تسردها صفحتها](/ar/build/#inside): جاهزة للتنزيل مع ~~كل إصدار~~ كل إصدار رئيسي، أو تُبنى على GitHub من [نموذج](/ar/build/). وتُثبَّت الإضافات الأخرى أدناه كلٌّ وحدها.

-   :material-fan: **[os-fanctl](/ar/plugins/os-fanctl/)**

    ---

    التحكم في المراوح من درجات الحرارة التي تنشرها النواة أصلاً، وإعادة كل مروحة إلى العتاد إن حدث
    أي خطأ.

-   :material-monitor-dashboard: **[os-frontpanel](/ar/plugins/os-frontpanel/)**

    ---

    معلومات الجدار الناري نفسه على شاشة LCD في واجهة الجهاز، والأزرار بجانبها لها عمل.

-   :material-heart-pulse: **[os-linkhealth](/ar/plugins/os-linkhealth/)**

    ---

    مراقبة كل منفذ فعلي، وتسمية الكابل أو المُرسِل الذي يتلف كما يسمّيه الهيكل.

-   :material-email-newsletter: **[os-netreport](/ar/plugins/os-netreport/)**

    ---

    ملخص مقروء للشبكة بالبريد في مواعيد محددة، بالعربية أو الإنجليزية.

-   :material-palette: **[os-theme-xgs](/ar/plugins/os-theme-xgs/)**

    ---

    XGS Silicon، سمة لواجهة الويب: فاتحة وداكنة وأخرى تتبع المتصفح.

-   :material-translate: **[opnsense-arabic](/ar/plugins/opnsense-arabic/)** و**[opnsense-rtl](/ar/plugins/opnsense-rtl/)**

    ---

    ترجمة عربية كاملة لواجهة OPNsense، والصفحة مرتّبة من اليمين إلى اليسار لقراءتها.

-   :material-timer-refresh: **[os-watchdog](/ar/plugins/os-watchdog/)**

    ---

    تفعيل مؤقّت المراقبة العتادي في المضيف، فالمضيف الذي يتوقف يُعيد عتادُه تشغيلَه، وقراءة سبب آخر
    إعادة تشغيل من مجموعة الشرائح. ويتنحّى حيث يُفعِّل os-xgs-npu المؤقّت.

-   :material-cog-sync: **[os-kernelfollow](/ar/plugins/os-kernelfollow/)**

    ---

    إعادة بناء كل وحدة نواة مسجّلة لديه، مبنيّة خارج مصادر النواة، للنواة التي سيُقلع بها الجهاز في
    المرة التالية، قبل ذلك الإقلاع.

-   :material-playlist-remove: **[os-blocklists](/ar/plugins/os-blocklists/)**

    ---

    قوائم حظر العناوين وأسماء DNS والدول وبصمات JA4 في صفحة واحدة؛ وعلى جهاز Sophos XGS يُخرَج
    الاتصال الذي يقطعه من المعالج المساعد أيضاً.

-   :material-lan-disconnect: **[os-portguard](/ar/plugins/os-portguard/)**

    ---

    حظر الأجهزة عند الجدار الناري بعناوين MAC الخاصة بها، وإلى جانبها قائمة بالأجهزة التي رآها خلال
    اليوم الماضي.

-   :material-shield-key: **[os-fallbackcrypto](/ar/plugins/os-fallbackcrypto/)**

    ---

    اختيار مُشغِّل التشفير في النواة الذي يُشفِّر أنفاق IPsec التي يحملها المضيف بنفسه: AES-NI، أو
    مُشغِّل OpenSSL، أو الاثنين معاً.

-   :material-sort-variant: **[os-trafficpriority](/ar/plugins/os-trafficpriority/)**

    ---

    أولوية لحركة مختارة - الصوت والألعاب وإدارة الجدار الناري نفسه - تُعلَّم بقيمة DSCP عبر pf،
    وتُعطى على XGS 3300 طابورًا خاصًّا بها في المبدّل.

-   :material-shape-outline: **[os-appcontrol](/ar/plugins/os-appcontrol/)**

    ---

    تسمّي تطبيق كل اتصال بمكتبة nDPI وتتصرّف بناءً عليه: جداول pf للقواعد والبوابات، والحظر، وقواعد
    Suricata.

-   :material-badge-account-horizontal-outline: **[os-useridentity](/ar/plugins/os-useridentity/)**

    ---

    من وراء العنوان: تسجيلات الدخول من وحدات التحكم بالمجال، ومحاسبة RADIUS، والبوابة المقيّدة،
    محفوظةً في جداول pf لكل مجموعة ولكل مستخدم.

-   :material-timer-sand: **[os-quota](/ar/plugins/os-quota/)**

    ---

    حصص وقت وحجم لكل مضيف أو مستخدم أو مجموعة، تُعدّ من pf مع ما يمرّره المعالج المساعد، وحظر عند
    الحدّ.

-   :material-wall-fire: **[os-modsecurity](/ar/plugins/os-modsecurity/)**

    ---

    جدار حماية لتطبيقات الويب أمام المواقع المنشورة عبر الجدار الناري: Apache مع ModSecurity ومجموعة
    قواعد OWASP Core Rule Set.

-   :material-clipboard-check-outline: **[os-configaudit](/ar/plugins/os-configaudit/)**

    ---

    قائمة فحص تُشغَّل على إعدادات الجدار الناري - القواعد وNAT والإدارة وكلمات المرور - مع درجة،
    ورابط إلى الصفحة التي تصلح كل ملاحظة.

-   :material-account-group: **[os-whoisonline](/ar/plugins/os-whoisonline/)**

    ---

    جدول واحد لكل المتصلين: جلسات البوابة المقيّدة وOpenVPN وIPsec وWireGuard جنبًا إلى جنب.

-   :material-file-cancel-outline: **[os-filetypes](/ar/plugins/os-filetypes/)**

    ---

    سياسة لأنواع الملفات - مسموحة أو مسجّلة أو محظورة بحسب النوع - تُكتب قواعدَ Suricata لنظام كشف
    التسلل في OPNsense.

-   :material-wifi-cog: **[os-hotspotpolicy](/ar/plugins/os-hotspotpolicy/)**

    ---

    سياسة واحدة لكل منطقة في البوابة المقيّدة: إلى أين يذهب عملاؤها بعد الدخول، وبأيّ سرعة يُنزّل
    كلٌّ منهم ويرفع، وهل يفحصهم Suricata.

-   :material-broadcast: **[os-pimd](/ar/plugins/os-pimd/)**

    ---

    صفحة لـ pimd، موجّه البث المتعدد PIM-SM، للشبكات التي تحتاج توجيه بث متعدد أبعد من وكيل IGMP.

-   :material-chart-timeline-variant: **[os-sflow](/ar/plugins/os-sflow/)**

    ---

    عدّادات الواجهات تُرسَل إلى جامعَين على الأكثر عيّناتِ عدّادات بصيغة sFlow الإصدار 5، ومعها ما
    يمرّره المعالج المساعد.

-   :material-remote-desktop: **[os-clientless](/ar/plugins/os-clientless/)**

    ---

    أعضاء مجموعة واحدة في OPNsense يدخلون Apache Guacamole من المتصفح، دون تثبيت شيء، عبر خوادم
    المصادقة الخاصة بالجدار الناري.

-   :material-access-point-network: **[os-openwisp](/ar/plugins/os-openwisp/)**

    ---

    نقاط الوصول في خادم OpenWISP يعمل في مكان آخر - صحتها وحالة إعدادها وعملاء Wi-Fi عليها - معروضةً
    في OPNsense.

</div>

## كيف يُدار

- **كل تغيير طلب دمج**، وتجري الفحوص على كلٍّ منها: الصياغة، وألا يكون فيه شيء خاص، وروابط الصفحات.
  وتُبنى المُشغِّلات على الجهاز بمترجمه هو، وكل تحذير فيها خطأ: فلا خادم على GitHub فيه معالج مساعد.
- **كل رقم مقيس ومصوَّر**، في صفحة تقول كيف أُخذ وعلى أي بناء للوحدة. والادعاء الذي يتبيّن خطؤه يُشطب
  في مكانه ولا يُحذف.
- **الإصدارات صغيرة ومتقاربة**: [سجلّ التغييرات](/project/changelog/) (بالإنجليزية) يُكتب من التعديلات،
  والجهاز يتحدّث من صفحة التحديثات فيه.
- **المشكلات تبلّغ عنها الأجهزة بنفسها**، حين يسمح مالكوها، دون عناوين ولا أرقام تسلسلية -
  [ما الذي يُرسل](/docs/problem-reports/) (بالإنجليزية).
- **ما يُكتشف في FreeBSD يعود إلى FreeBSD**، تغييرًا مستقلًا: صارت libpfctl تبلّغ عن أخطاء
  `PFNL_CMD_GET_STATUS` ‏([freebsd/freebsd-src#2653](https://github.com/freebsd/freebsd-src/pull/2653))، وهو في
  الفرع الرئيسي لـFreeBSD منذ 2026-12-21 بالإيداع
  [`cf585c5a7cb3`](https://github.com/freebsd/freebsd-src/commit/cf585c5a7cb3) (بالإنجليزية).

صفحات هذا القسم صفحات المستودع نفسه، بالإنجليزية: [المساهمة](/project/contributing/)،
و[التصميم](/project/design/)، و[الإصدار](/project/releasing/)، و[الأمان](/project/security/)،
و[ميثاق السلوك](/project/code-of-conduct/).
