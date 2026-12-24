# Simülasyon rehberi

Bu rehber, WRO 2027 Future Engineers (Advanced) sahasını bilgisayarında açman için yazıldı.
ROS, Gazebo ya da Linux bilmen gerekmiyor.

> **Robot henüz yok.** Şu an yalnızca saha var: raflar, kutular, koniler, tezgâh ve kartlar.

![Simülasyondaki saha](images/mission1_angled.jpg)

**İçindekiler**

1. [Bu simülasyon ne işe yarar?](#1-bu-simülasyon-ne-işe-yarar)
2. [Bilgisayarı hazırlama (bir kez)](#2-bilgisayarı-hazırlama-bir-kez)
3. [Projeyi indirme ve derleme (bir kez)](#3-projeyi-indirme-ve-derleme-bir-kez)
4. [Sahayı açma (her seferinde)](#4-sahayı-açma-her-seferinde)
5. [Ayarlar: mission, seed ve diğerleri](#5-ayarlar-mission-seed-ve-diğerleri)
6. [Gazebo penceresini kullanma](#6-gazebo-penceresini-kullanma)
7. [Sahada ne nerede?](#7-sahada-ne-nerede)
8. [Sık karşılaşılan sorunlar](#8-sık-karşılaşılan-sorunlar)
9. [Dosyalar ve ölçüler](#9-dosyalar-ve-ölçüler)
10. [Yapay zekâ kullanımı](#yapay-zekâ-kullanımı)
11. [Lisans](#lisans)

## 1. Bu simülasyon ne işe yarar?

Gerçek saha ve gerçek robot olmadan yazılım denememizi sağlar. Robotu eklediğimizde
çarpma, devrilme ve kutu taşıma gibi durumları önce burada göreceğiz.

Karşına çıkacak kelimeler:

| Kelime | Anlamı |
|---|---|
| **Terminal** | Bilgisayara yazıyla komut verdiğin pencere. Ubuntu'da `Ctrl+Alt+T` ile açılır |
| **ROS 2** | Robot programlarının birbiriyle konuşmasını sağlayan yazılım. "Jazzy" kullandığımız sürümün adı |
| **Gazebo** | Fizik kurallarını taklit eden 3 boyutlu simülasyon programı. "Harmonic" kullandığımız sürümün adı |
| **Workspace** | Projelerin durduğu ve derlendiği klasör. Bizimki `~/wro_ws` |
| **Package** | Belirli bir işi yapan kod klasörü. Saha paketinin adı `wro_smart_warehouse` |
| **Launch** | Gereken programları tek komutla başlatan dosya |

`~` işareti kendi Ev (Home) klasörün demektir.

**Komutlar nasıl çalıştırılır?** Kutudaki satırı kopyala, terminale `Ctrl+Shift+V` ile yapıştır,
`Enter`'a bas. Bitmesini bekle, sonra sıradakine geç. `sudo` ile başlayan komutlar parolanı
sorar. Yazarken ekranda hiçbir şey görünmez, bu normaldir.

## 2. Bilgisayarı hazırlama (bir kez)

Gerekenler: **Ubuntu 24.04**, **ROS 2 Jazzy**, **Gazebo Harmonic**.

ROS 2 Jazzy ve Gazebo Harmonic zaten kuruluysa [3. adıma](#3-projeyi-indirme-ve-derleme-bir-kez) geç.

Aşağıdaki komutlar resmî belgelerden alındı. Bir şey ters giderse oraya bak, çünkü zamanla değişebilirler:

- [ROS 2 Jazzy, Ubuntu kurulumu](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)
- [Gazebo Harmonic, ROS ile kurulum](https://gazebosim.org/docs/harmonic/ros_installation/)

**2.1. ROS 2'nin indirileceği adresi Ubuntu'ya tanıt.**

```bash
sudo apt install software-properties-common
sudo add-apt-repository universe
```

```bash
sudo apt update && sudo apt install curl -y
export ROS_APT_SOURCE_VERSION=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/ros-infrastructure/ros-apt-source/releases/latest | awk -F/ '{print $NF}')
curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo ${UBUNTU_CODENAME:-${VERSION_CODENAME}})_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb
```

**2.2. Bilgisayarı güncelle, sonra ROS 2'yi ve geliştirme araçlarını kur.** İndirme büyüktür, uzun sürebilir.

```bash
sudo apt update
sudo apt upgrade
```

```bash
sudo apt install ros-jazzy-desktop ros-dev-tools
```

`ros-dev-tools`, kodu derleyen `colcon` programını da getirir. Kurulum "dependency" (bağımlılık)
hatası verirse resmî sayfadaki `noble-updates` uyarısına bak.

**2.3. Gazebo'yu ve ROS bağlantısını kur.** Bu paket Jazzy'ye uygun Gazebo sürümünü (Harmonic) kendisi getirir.

```bash
sudo apt-get install ros-jazzy-ros-gz
```

**2.4. Git'i kur.** Git, projeyi GitHub'dan indirmek için gerekli.

```bash
sudo apt install git
```

## 3. Projeyi indirme ve derleme (bir kez)

Workspace klasörünü oluştur ve içine gir:

```bash
mkdir -p ~/wro_ws/src
cd ~/wro_ws/src
```

Projeyi GitHub'dan indir:

```bash
git clone https://github.com/WRO2027-future-engineers-HeavenDistrict/WRO2027-future-engineers.git
```

Workspace'in ana klasörüne dön, ROS 2'yi bu terminale tanıt ve derle:

```bash
cd ~/wro_ws
source /opt/ros/jazzy/setup.bash
colcon build
```

Sonunda `Summary: 1 package finished` yazmalı. (Workspace'inde başka paketler varsa sayı büyük olur.)
Derleme, `~/wro_ws` içinde `build`, `install` ve `log` klasörlerini oluşturur. Bunlara elle dokunma.

**Proje daha sonra güncellenirse** yeni hâlini al ve yeniden derle:

```bash
cd ~/wro_ws/src/WRO2027-future-engineers
git pull
cd ~/wro_ws
source /opt/ros/jazzy/setup.bash
colcon build
```

## 4. Sahayı açma (her seferinde)

Yeni bir terminal aç. Yalnızca iki komut var.

**1.** Projeyi bu terminale tanıt. Her yeni terminalde bir kez gerekir:

```bash
source ~/wro_ws/install/setup.bash
```

**2.** Sahayı aç:

```bash
ros2 launch wro_smart_warehouse field.launch.py mission:=1 seed:=5
```

İkinci komutun parçaları:

| Parça | Anlamı |
|---|---|
| `ros2 launch` | "Bir launch dosyası çalıştır" |
| `wro_smart_warehouse` | Paketin adı |
| `field.launch.py` | O paketteki launch dosyası |
| `mission:=1` | Görev 1'in sahasını kur |
| `seed:=5` | 5 numaralı dizilimi kullan |

Birkaç saniye içinde Gazebo penceresi açılır.

**Kapatmak için** komutu yazdığın terminale dön ve `Ctrl+C`'ye bas. Kapanırken `[ERROR]` ile
başlayan ve `process has died ... exit code -2` diyen bir satır görebilirsin. Bu bir arıza değil,
Gazebo'yu senin durdurduğunu söylüyor.

## 5. Ayarlar: mission, seed ve diğerleri

Ayarlar komutun sonuna `isim:=değer` biçiminde yazılır. `:=` işaretinin iki yanında boşluk olmaz.
Yazmadığın ayar varsayılan değerini alır.

| Ayar | Varsayılan | Yazabileceklerin | Ne yapar? |
|---|---|---|---|
| `mission` | `1` | `1`, `2` | Hangi görevin sahasının kurulacağını seçer |
| `seed` | `1` | `0`, `1`, `2`, ... veya `random` | Rastgele dizilimin numarası |
| `gui` | `true` | `true`, `false` | `false`: pencere açılmaz, simülasyon arka planda çalışır |
| `nvidia` | `auto` | `auto`, `true`, `false` | Çizimi NVIDIA ekran kartında yapar. `auto`: kart varsa kullanır |
| `out_dir` | boş | bir klasör yolu | Üretilen dünya dosyasının yeri. Boşsa `/tmp/wro_smart_warehouse/` altına yazılır |

### mission: hangi görev?

**`mission:=1`, sipariş toplama.** Dokuz raf gözünün hepsinde boş birer kutu var. 1-5 numaralı sipariş
alanlarında noktalı kartlar duruyor, 6. alan boş. Tezgâhın üstü de boş.

![Görev 1, üstten](images/mission1_top.jpg)

**`mission:=2`, ürün sınıflandırma.** Tezgâhta dört kutu var ve her birinin içinde bir ürün duruyor:
silindir, piramit ya da blok. Her raf sırasında da bir boş kutu var. Kart yok.

![Görev 2, üstten](images/mission2_top.jpg)

![Görev 2, tezgâhtaki kutular ve ürünler](images/mission2_bench.jpg)

### seed: hangi dizilim?

Yarışmada bazı şeylerin yeri kurayla belirlenir. Simülasyonda kuranın yerini `seed` tutar.
Onu dizilimin numarası gibi düşün:

- **Aynı görev ve aynı seed her zaman aynı sahayı verir**, herkesin bilgisayarında. "Görev 1, seed 5'te
  robot koniye çarpıyor" dersen arkadaşın birebir aynı sahayı açabilir.
- Farklı bir sayı çoğunlukla farklı bir dizilim verir.
- `seed:=random` rastgele bir sayı seçer. Seçilen sayı terminalde `mission 1, seed 48213` gibi yazar.
  Aynı sahayı tekrar açmak için o sayıyı kullan.

Seed şunları değiştirir: konilerin hangi koridorlarda olduğunu, başlangıç istasyonunu, Görev 1'de kart
sayılarını, Görev 2'de ürünleri ve raflardaki kutuların yerini.

### Hazır örnekler

```bash
# Görev 1, 5 numaralı dizilim
ros2 launch wro_smart_warehouse field.launch.py mission:=1 seed:=5
```

```bash
# Görev 2, 12 numaralı dizilim
ros2 launch wro_smart_warehouse field.launch.py mission:=2 seed:=12
```

```bash
# Görev 2, her açılışta başka bir dizilim
ros2 launch wro_smart_warehouse field.launch.py mission:=2 seed:=random
```

```bash
# Pencere açmadan çalıştır
ros2 launch wro_smart_warehouse field.launch.py mission:=1 seed:=5 gui:=false
```

## 6. Gazebo penceresini kullanma

| Ne yapmak istiyorsun? | Nasıl? |
|---|---|
| Görüntüyü kaydırma | Sol tuşa basılı tutup sürükle |
| Kamerayı döndürme | `Shift` + sol tuşa basılı tutup sürükle (ya da farenin orta tuşuyla) |
| Yakınlaşma, uzaklaşma | Fare tekerleği (ya da sağ tuşa basılı tutup sürükle) |
| Oynatma, durdurma | Sol alttaki oynat/duraklat düğmesi |
| Kapatma | Terminalde `Ctrl+C` |

Simülasyon açıldığında zaten çalışır durumdadır. Robot olmadığı için hiçbir şey hareket etmez, bu normaldir.
Alt köşedeki yüzde, simülasyonun gerçek zamana göre hızıdır. %100'e yakın olması iyidir.

## 7. Sahada ne nerede?

![Raf, koridor ve alan numaraları](images/field_map.jpg)

- **Raf gözleri (1-9):** Üç raf sırası var. Tezgâha bakarken soldaki sıra 1-3, ortadaki 4-6, sağdaki 7-9.
  Her sırada küçük numara tezgâha en yakın olanıdır. Kutular orta katta durur.
- **Koridorlar (1-4):** Rafların arasındaki ve yanındaki yollar, soldan sağa numaralı.
- **Koniler:** Ya 1 ve 3 numaralı ya da 2 ve 4 numaralı koridorlar kapalıdır. Kapalı her koridorda iki koni
  durur. Koniler çarpınca devrilebilir.
- **Tezgâh:** Ön duvara dayalı siyah masa. Görev 2'de ürün kutuları burada durur.
- **Sipariş alanları (1-6):** Tezgâhın iki yanında. Görev 1'de 1-5'in üstünde 1 ile 9 arası noktası olan
  kartlar bulunur.
- **İstasyonlar:** Soldaki ve sağdaki sarı şarj istasyonları. Mata basılı resimlerdir, yükseklikleri yoktur.
  Robotun başlayacağı istasyon açılışta terminale `start station: left` (sol) ya da `right` (sağ) diye yazılır.

Kutunun altında bir yüzden öbürüne geçen boşluk, kaldırma mekanizması için önemli:
yaklaşık **55 mm geniş ve 12 mm yüksek**. Raflarda bu boşluk koridora bakar.

![Raftaki kutunun altındaki boşluk](images/mission1_box.jpg)

![Raflar yakından](images/mission1_rack.jpg)

## 8. Sık karşılaşılan sorunlar

**`Package 'wro_smart_warehouse' not found`**
Bu terminalde projeyi tanıtmamışsın. Çalıştır ve yeniden dene:

```bash
source ~/wro_ws/install/setup.bash
```

**`ros2: command not found` ya da `ros2: komut yok`**
Sebep aynı, çözüm de aynı. Düzelmezse ROS 2 kurulu değildir, [2. adıma](#2-bilgisayarı-hazırlama-bir-kez) dön.

**`install/setup.bash: No such file or directory` ya da `Böyle bir dosya ya da dizin yok`**
Proje henüz derlenmemiş. [3. adımdaki](#3-projeyi-indirme-ve-derleme-bir-kez) derlemeyi yap.

**Pencere yavaş**
NVIDIA kartı varsa otomatik kullanılır, ayrıca bir şey yapman gerekmez. Pencereye ihtiyacın yoksa
`gui:=false` ile çalıştır.

**Pencere açılmıyor**
Önce `gui:=false` ile dene. O çalışıyorsa sorun yalnızca görüntüdedir. NVIDIA kartı olan bir bilgisayarda
`nvidia:=false` ile çizimi öbür ekran kartına alıp tekrar dene.

**Değişikliğim görünmüyor, eski saha açılıyor**
Açık Gazebo'yu `Ctrl+C` ile kapat, yeniden derle ve tekrar aç. Derleme, dosyaları `install` klasörüne kopyalar;
Gazebo oradaki kopyayı kullanır. Dünya dosyası da yalnızca açılışta üretilir.

```bash
cd ~/wro_ws
source /opt/ros/jazzy/setup.bash
colcon build
```

## 9. Dosyalar ve ölçüler

```text
WRO2027-future-engineers/
├── README.md                    kısa tanıtım (İngilizce)
├── LICENSE
├── docs/
│   ├── SIMULASYON.md            bu rehber
│   └── images/                  ekran görüntüleri
└── wro_smart_warehouse/         saha paketi
    ├── config/field.yaml        BÜTÜN ölçüler, renkler, kütleler
    ├── launch/field.launch.py   sahayı açan dosya
    ├── media/                   mat görseli
    ├── scripts/                 yardımcı programlar
    ├── test/                    otomatik testler
    └── wro_smart_warehouse/     Python kodu (dizilim ve dünya üretimi)
```

**Ölçü değiştirmek** için yalnızca `wro_smart_warehouse/config/field.yaml` dosyasını düzenle, sonra yeniden derle.
Birimler milimetre ve gramdır. Testler bilinen saha ölçülerini ayrıca kontrol eder. Bir ölçüyü bilerek
değiştirdiysen ilgili test hata verir, onu da güncellemek gerekir.

Paketin nasıl çalıştığı, testler ve ölçüm programı için: [paketin teknik README'si](../wro_smart_warehouse/README.md) (İngilizce).

### Tahmin ettiğimiz değerler

Bunları kurallardan alamadık, varsaydık. Gerçek sahayı görünce kontrol etmeliyiz:

| Ne? | Kullandığımız değer |
|---|---|
| Saha duvarının kalınlığı | 20 mm |
| Raf ayaklarının ve alt çubukların kesiti | 15 x 15 mm |
| Raflardaki kırmızı kenar şeridinin derinliği | 5 mm |
| Tezgâhın üst tablası ve ayaklarının kalınlığı | 15 mm |
| Kutunun duvar kalınlığı | 3 mm |
| Koninin taban plakası kalınlığı | 5 mm |
| Koni gövdesinin çapı | altta 65 mm, üstte 14 mm |
| Kart kalınlığı ve nokta çapı | 0,5 mm ve 16 mm |
| Sürtünme katsayısı | her yerde 0,6 |

Kutunun ayakları kurallardaki Şekil 7'den, raf ve koni yerleri mat çiziminden ölçüldü. Bunlarda birkaç
milimetre sapma olabilir. `field.yaml` içinde her değerin yanında kaynağı yazar: `K` kural, `M` ölçüm, `V` varsayım.

### Otonom kod hile yapmasın

Her açılışta iki dosya üretilir: `world.sdf` (sahanın kendisi) ve `answer_key.json` (hangi nesnenin nerede
olduğu). **Robotun yazılımı bu dosyaları ve Gazebo'nun konum bilgilerini okumamalı.** Gerçek sahada böyle bir
bilgi yok, robot yalnızca sensörleriyle görür. Dosyalar bizim sonucu kontrol etmemiz içindir.

## Yapay zekâ kullanımı

Yarışma kuralı 7.21 yapay zekâ kullanımının belirtilmesini istiyor.

- **Araç:** Claude (Anthropic).
- **Ne için kullanıldı:** Saha paketinin kodu, `field.yaml` içindeki ölçülerin kurallardan ve mat çiziminden
  çıkarılması, otomatik testler, ekran görüntüleri ve bu belgeler Claude ile hazırlandı.
- **Takımın rolü:** ROS 2 ve Gazebo kullanma fikri ve isteklerin belirlenmesi takıma ait. Ortaya çıkan sahayı takım onayladı.
- **Kontroller:** Testleri ve simülasyon ölçümlerini Claude yazdı ve çalıştırdı. Bu bölüm, takımın kodu satır satır
  incelediği anlamına gelmez.

Takım kodu inceledikçe veya değiştirdikçe bu bölüm güncellenmeli.

## Lisans

Kod [MIT lisansı](../LICENSE) altında. **Mat görseli bu lisansa dahil değil:**
`wro_smart_warehouse/media/warehouse_mat.png` ve ekran görüntülerinde görünen mat tasarımı WRO'ya aittir,
burada yalnızca sahayı simüle etmek için bulunuyor.
