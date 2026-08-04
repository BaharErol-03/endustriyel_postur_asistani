import argparse
from orkestrasyon.fabrika_modu_hatti import FabrikaModuHatti
from orkestrasyon.ofis_modu_hatti import OfisModuHatti

def main():
    parser = argparse.ArgumentParser(description="Endüstriyel Postür ve Ergonomi Asistanı")
    
    # required=True yaptık, default değerini sildik. Artık komut girmek zorunlu!
    parser.add_argument(
        "--mod", 
        type=str, 
        required=True, 
        choices=["ofis", "fabrika"], 
        help="Çalıştırılacak hattı seçin: --mod ofis veya --mod fabrika"
    )
    
    parser.add_argument(
        "--video", 
        type=str, 
        default="test_video.mp4",
        help="İşlenecek video kaynağının yolu (Kamera için 0 yazılabilir)"
    )

    args = parser.parse_args()

    # Terminalden girilen komuta göre ilgili sınıfı tetikle
    if args.mod == "fabrika":
        print(">>> Fabrika (Üretim Hattı) Motoru Yükleniyor...")
        hat = FabrikaModuHatti(video_kaynagi=args.video)
        hat.calistir()
        
    elif args.mod == "ofis":
        print(">>> Ofis Modu Hattı Yükleniyor...")
        hat = OfisModuHatti(video_kaynagi=args.video)
        hat.calistir()

if __name__ == "__main__":
    main()