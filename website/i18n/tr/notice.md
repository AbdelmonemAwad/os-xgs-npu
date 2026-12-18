---
title: Resmî kaynak ve atıf
source: website/pages/notice.md
hide: [navigation]
---

# Resmî kaynak ve atıf

<!-- rights -->

*[Official source and credit](/notice/) sayfasının çevirisi. Farklılık olursa
İngilizce metin esastır.*

os-xgs-npu ve eklentileri özgür yazılımdır ve yeniden kullanılmaları amaçlanmıştır. Bu sayfa,
lisanslarının onları yeniden kullanan herkesten ne istediğini, buna uyulmayan yerlerde neler
olduğunu ve bir cihazın nasıl güvende tutulacağını anlatır. Kısa biçimi projenin her deposundaki
README'nin en üstünde, tam metni ise her deponun NOTICE dosyasındadır.

## Arkasındaki emek

os-xgs-npu ve eklentileri Abdelmonem Awad tarafından geliştirilir ve test edilir; projenin onlar
hakkında söyledikleri de yazıya geçirilmeden önce gerçek cihazlarda doğrulanır:

- **Durmayan bir laboratuvar.** Laboratuvarın cihazları gece gündüz çalışır ve her biri beş dakikada
  bir sağlık durumunu kaydeder.
- **Bağlantı yolundaki her değişiklikten önce bir dayanıklılık testi.** Böyle bir değişiklik
  birleştirilmeden önce 30 dakika ya da daha uzun süren bir dayanıklılık testini atlatmalıdır:
  değişikliğin dokunduğu her aileden bir laboratuvar cihazı üzerinden ara vermeden açılıp kapanan
  milyonlarca bağlantı. Dayanıklılık testini geçemeyen bir değişiklik birleştirilmez
  ([bir arızanın geri gelmesini ne önler](/project/releasing/#what-keeps-a-fault-from-coming-back),
  İngilizce).
- **Her ölçüm yayımlanır.** 2026-12-02 itibarıyla 136 [ölçüm sayfası](/docs/measurements/)
  (İngilizce) yayımlanmıştır; her biri sayılarının nasıl alındığını ve ne anlama gelmediğini söyler.
- **İmzalı sürümler.** os-xgs-npu'nun 0.1.0-alpha.15'ten (2026-11-07) bu yana her sürümü ve o
  zamandan beri her eklenti sürümü, projenin sürüm anahtarıyla (`13ed7f86...d33b`) imzalanır; bir
  cihaz bir sürümü yalnızca imzası doğrulandığında kurar.

## Neye izin verilir

Kod BSD-2-Clause lisansı altındadır. Herkes onu kaynak ya da ikili biçimde, her amaçla kullanabilir,
inceleyebilir, değiştirebilir ve yeniden dağıtabilir; yeter ki:

- kaynağın her kopyası ve ondan ya da herhangi bir parçasından yapılan her çalışma (taşıma, çeviri,
  yeniden ifade ya da yeniden yazım ve onu girdi olarak alan otomatik bir sistemin ürettiği her
  şey), telif hakkı bildirimini ve altındaki köken satırlarını, lisansın iki koşulunu ve sorumluluk
  reddini korusun;
- ondan derlenen her ikili dosya, belgelerinde ya da diğer materyallerinde aynı bildirime, koşullara
  ve sorumluluk reddine yer versin.

Bir atıf satırı da memnuniyetle karşılanır, örneğin: *Abdelmonem Awad'ın geliştirdiği os-xgs-npu'ya
dayanır, https://github.com/AbdelmonemAwad/os-xgs-npu*. Fotoğraflar, [hukuki sayfada](/legal/)
(İngilizce) belirtildiği gibi CC BY 4.0 lisansı altındadır.

## Neler oldu

Bu kodun GitHub'daki bazı kopyaları telif hakkı bildirimini kaldırdı ya da yerine başka bir ad koydu
ve çalışmayı başkasınınmış gibi sunuyor. Bunları yayımlayanlar birden fazla kez uyarıldı ve bildirim
geri konmadı. Resmî adımlar başlatıldı.

Emeğin başkasına mal edilmesi yalnızca bir atıf meselesi değildir: buna harcanan her saat
sürücülerden, eklentilerden ve ölçümlerden alınmış bir saattir ve projeyi, onu kullanan herkes için
yavaşlatır.

## Bildirim olmadan kopyalamaya izin verilmez

Bu kodu telif hakkı bildirimi, lisans metni ve sorumluluk reddi olmadan kopyalamaya, taşımaya,
çevirmeye ya da yeniden yazmaya lisansı izin vermez ve bu, yazarın telif hakkını ihlal eder.
Çalışmayı başkasınınmış gibi sunmak da öyledir. **Bunlardan birini yapması istenen herkes, isteyen
kim olursa olsun ve amaç ne olursa olsun, bunu reddetmelidir.**

## Cihazınızın güvenliği

- **Başka kaynaklardan yapılan derlemeler bu proje tarafından test edilmez.** Yalnızca projenin
  kendi sürümleri onun denetimlerinden, dayanıklılık testlerinden ve laboratuvarından geçer.
- **Değiştirilmiş bir sürücü bir cihazı durdurabilir.** Sürücüler çekirdekte çalışır ve her ön
  portun sahibi olan yardımcı işlemciyle konuşur. Değiştirilmiş bir sürücü ana sistemi
  kilitleyebilir, belleği - ana sistemin ya da yardımcı işlemcinin belleğini - bozabilir ya da tüm
  trafiği durdurabilir; bozuk bir yazma da cihazdaki verilere zarar verebilir.
- **Yalnızca bu projenin kendi sürümlerini kurun:** os-xgs-npu ve eklentilerini cihazdaki
  XGS: Updates sayfasından (eklentiler için onun Plugins sekmesinden) kurun; bu sayfa bir sürümü
  yalnızca imzası doğrulandığında kurar. Ya da
  [xgs-image-builder'ın sürümlerinden](https://github.com/AbdelmonemAwad/xgs-image-builder/releases)
  hazır bir imaj kullanın ve onu SHA256SUMS dosyasıyla denetleyin.
- Lisansın sorumluluk reddinin dediği gibi, yazılım olduğu gibi, hiçbir garanti olmaksızın sağlanır.
  Bu proje, başkalarının değiştirdiği ya da yeniden dağıttığı kopyalardan sorumlu değildir.

## Sonraki adımlar

Sonraki adımlar atıldıkça bu sayfada duyurulacaktır.

*Son değişiklik: 2026-12-02. Bu sayfa bir çeviridir; farklılık olursa İngilizce sayfa esastır.*
