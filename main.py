import argparse
from orkestrasyon.ofis_modu_hatti import OfisModuHatti
from orkestrasyon.fabrika_modu_hatti import FabrikaModuHatti
from orkestrasyon.operator_modu_hatti import OperatorModuHatti

def main():
    parser = argparse.ArgumentParser(description="Ergonomi Asistanı - Çalışma Modu Seçimi")
    
    # Sadece mod seçimi var, 'operator' eklendi
    parser.add_argument('--mod', type=str, choices=['ofis', 'fabrika', 'operator'], required=True, 
                        help="'ofis', 'fabrika' veya 'operator' modundan birini seçin.")
    
    args = parser.parse_args()

    # İlgili hattı argümansız (kendi varsayılan kaynağıyla) başlatma
    if args.mod == 'ofis':
        hat = OfisModuHatti()
        hat.calistir()
    elif args.mod == 'fabrika':
        hat = FabrikaModuHatti()
        hat.calistir()
    elif args.mod == 'operator':
        hat = OperatorModuHatti()
        hat.calistir()

if __name__ == "__main__":
    main()