// Fichier : DeuxVoyants.ino (a completer)

// ----- Classe Voyant : traduction du diagramme UML -----
class Voyant {
private:
    uint8_t broche;
    bool allume{false};

public:
    Voyant(uint8_t numeroBroche) : broche{numeroBroche} {}

    // Configure la broche : a appeler dans setup()
    void begin() {
        pinMode(broche, OUTPUT);
        eteindre();
    }

    void allumer() {
        // A COMPLETER : memoriser l'etat, puis ecrire HIGH sur la broche
    }

    void eteindre() {
        // A COMPLETER
    }

    void basculer() {
        // A COMPLETER : allume si eteint, eteint si allume (utiliser allumer() et eteindre())
    }

    bool estAllume() const {
        return allume;
    }
};

// ----- Programme principal : deux objets de la classe Voyant -----
Voyant voyantA{LED_BUILTIN};
Voyant voyantB{8};

void setup() {
    voyantA.begin();
    voyantB.begin();
}

void loop() {
    voyantA.basculer();
    if (voyantA.estAllume()) {
        voyantB.basculer();      // B change d'etat une fois sur deux
    }
    delay(500);
}
