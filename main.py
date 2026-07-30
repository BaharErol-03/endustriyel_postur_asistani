import argparse
from orkestrasyon.ofis_modu_hatti import OfisModuHatti
from orkestrasyon.fabrika_modu_hatti import FabrikaModuHatti

def main():
    # Komut satırı argümanlarını (parametreleri) tanımlıyoruz
    parser = argparse.ArgumentParser(description="Ergonomi Asistanı - Çalışma Modu Seçimi")
    parser.add_argument('--mod', type=str, choices=['ofis', 'fabrika'], required=True, 
                        help="'ofis' veya 'fabrika' modundan birini seçin.")
    
    args = parser.parse_args()

    if args.mod == 'ofis':
        hat = OfisModuHatti()
        hat.calistir()
    elif args.mod == 'fabrika':
        hat = FabrikaModuHatti()
        hat.calistir()

if __name__ == "__main__":
    main()