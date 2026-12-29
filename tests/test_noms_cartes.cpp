// Le nom interne d'une carte et le nom qu'on montre au joueur.
//
// `get_nom()` rend l'identifiant qui sert de cle partout -- recherche d'un
// monument, comparaison a l'achat, table de reference. Les confondre a deja
// fait afficher « ChampBle » dans le journal du tour.

#define DOCTEST_CONFIG_IMPLEMENT_WITH_MAIN
#include "doctest.h"

#include "Carte.h"

TEST_CASE("un identifiant de la table rend son nom lisible") {
    CHECK(nom_lisible("ChampBle") == "Champs de blé");
    CHECK(nom_lisible("HotelDeVille") == "Hôtel de ville");
    CHECK(nom_lisible("Restaurant5Etoiles") == "Restaurant 5 étoiles");
}

TEST_CASE("un identifiant absent de la table se rend lui-meme") {
    // Une carte ajoutee sans entree dans la table retombe sur son identifiant :
    // c'est visible dans l'interface, donc corrigeable, plutot que silencieux.
    CHECK(nom_lisible("CarteQuiNExistePas") == "CarteQuiNExistePas");
    CHECK(nom_lisible("") == "");
}

TEST_CASE("le nom lisible se rend par reference stable") {
    // `get_nom_affiche()` rend une reference sur l'entree de la table : elle
    // doit survivre a l'appel, sans quoi tout affichage lirait un temporaire
    // detruit.
    const std::string& premier = nom_lisible("Boulangerie");
    const std::string& second = nom_lisible("Boulangerie");
    CHECK(&premier == &second);
}
