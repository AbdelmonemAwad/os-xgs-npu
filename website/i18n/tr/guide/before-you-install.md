---
source: docs/guide/before-you-install.md
source_reviewed: 2026-12-29
---

# Kurmadan önce

*[Before you install](/docs/guide/before-you-install/) sayfasının çevirisi. Farklılık olursa İngilizce metin
esastır.*

Bu projeyle bir Sophos XGS'e OPNsense kurmadan önce bilinmesi gereken her şey, tek sayfada.

## 1. Her cihazın bir kez ihtiyaç duyduğu iki güncelleme

- **os-xgs-npu 0.1.0-alpha.15 veya üstü** (2026-11-07): imzalı olan ve kurulmadan önce denetlenen ilk sürüm.
  [Sizinkini nasıl kontrol edersiniz](/news/update-once-signed-releases/) (İngilizce).
- **OPNsense 26.7.8 veya üstü**: PHP2Shell açığını kapatır (2026-10-21). Test cihazında da, ve daha eski bir OPNsense ile
  başlayan hazır imajı kurduktan hemen sonra da. [PHP2Shell nedir](/news/update-opnsense-php2shell/) (İngilizce).

İkisi de adım adım: [güncelleme](/docs/guide/updating/) (İngilizce).

## 2. Cihazda en son çalışan üretici sürümü

Yardımcı işlemci, üretici sisteminin cihaza yapılan son kurulumunun oraya koyduğu yazılımı korur; OPNsense kurmak onu
olduğu gibi bırakır.

| son üretici sürümü | bu projeyle |
|---|---|
| 21 veya 22 | en iyisi: en kararlı olanlar |
| 23 | destekleniyor |
| 19.5 | 21 sürümü gibi ele alınır ([#1397](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1397), [#1237](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1237)) |
| 19.0 veya 20 | henüz desteklenmiyor ([#1303](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1303)): imajdan önce bir kez üretici sürümü 21 veya 22'yi kurun |

Daha fazlası: [en son hangi üretici sürümü çalıştı](/docs/guide/step-by-step/#which-vendor-version-it-ran-last) (İngilizce).

## 3. MGMT kendi alt ağında

MGMT'yi varsayılan adresinde, 192.168.100.1/24'te bırakın. Ona asla LAN'ın alt ağından bir adres vermeyin ve onu ön
portlarla aynı köprüye koymayın: son ayarlanan arayüz yanıt vermez olur
([ölçüldü](/docs/measurements/subnets-check-2026-10-31/)). Tek ağdaki birkaç ön port tek bir köprüdür, adres de köprünün
üzerindedir. [Nedeni ve geri kalanı](/docs/guide/installing/#the-first-boot-assigns-the-front-ports) (İngilizce).

## 4. Cihaz sizin, karar sizin

Buradaki hiçbir şey herhangi bir garanti taşımaz ve donanımınıza, ağınıza ya da verilerinize yapacaklarından başka hiç
kimse sorumlu değildir. Kurarsanız karar da sonuçları da sizindir. Bir sürümü, bağlı olduğunuz bir ağı ona emanet
etmeden önce, erişebildiğiniz bir cihazda deneyin.

## 5. Resmî kaynak ve lisans

os-xgs-npu ve eklentileri Abdelmonem Awad tarafından geliştirilir ve test edilir. Kodun yeniden kullanılması BSD-2-Clause
lisansı altında memnuniyetle karşılanır: telif hakkı bildirimi, lisans metni ve sorumluluk reddi her kopyada ve koddan ya
da herhangi bir parçasından türetilen her çalışmada kalır. Başka kaynaklardan yapılan derlemeler bu proje tarafından test
edilmez ve değiştirilmiş bir çekirdek sürücüsü bir cihazı durdurabilir ya da verilerine zarar verebilir: yalnızca bu
projenin imzalı sürümlerini kurun. [Bildirimin tamamı](/tr/notice/).

## 6. Henüz tamamlanmayanlar

İşin büyük bölümü bitti, kalanı güncellemelerle geliyor. Her ailenin tablosuna göre ağırlıklandırılmış tamamlanma:
[**XGS 3300: <!-- weighed: XGS 3300 -->**](/docs/families/octeon-tx-reference/#where-this-stands) ve
[**XGS 136: <!-- weighed: XGS 136 -->**](/docs/families/armada/#where-this-stands). Her birinde neyin eksik olduğu
[karşılaştırma sayfasında](/docs/families/parity/) (İngilizce), rakamların 2026-10-22'de neden düşüp geri geldiği ise
[o günün keşiflerinde](/docs/findings/discoveries-2026-10-22/) (İngilizce).

Desteklenen diğer modeller burada henüz çalıştırılmadı. Test için bunlardan cihazlar satın alınacak; o zamana kadar test
edilmedi olarak işaretlenen her modeli ilk sahibinin raporu doğrular ya da düzeltir.
