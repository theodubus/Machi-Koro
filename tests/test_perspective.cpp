// Les invariants de la table et de la camera.
//
// `Perspective` porte toute la geometrie du plateau : si l'un de ces
// invariants tombe, la mise en page entiere se deplace sans que rien ne le
// signale. Ces tests ne jugent pas l'allure du rendu -- cela se regarde a
// l'oeil, sur une capture -- mais les proprietes dont `ScenePlateau` se sert
// pour decider ou poser les cartes.

#define DOCTEST_CONFIG_IMPLEMENT_WITH_MAIN
#include "doctest.h"

#include "Perspective.h"

#include <cmath>

TEST_CASE("la profondeur d'une carte est proportionnelle a sa largeur") {
    // `poser_cartes` inverse cette relation pour trouver la plus grande carte
    // qui tienne en deux rangees : il divise par `profondeur_carte(1)`. La
    // division n'a de sens que si la fonction est lineaire.
    const double unite = Perspective::profondeur_carte(1);
    CHECK(unite > 0);
    CHECK(Perspective::profondeur_carte(100) == doctest::Approx(100 * unite));
    CHECK(Perspective::profondeur_carte(37) == doctest::Approx(37 * unite));
}

TEST_CASE("l'ovale se pince a ses deux pointes") {
    // C'est la raison d'etre du cadrage : la pointe proche est la ou le joueur
    // pose ses cartes, et elle n'a pas de largeur. La table deborde donc du
    // cadre par le bas pour que la bande visible reste large.
    CHECK(Perspective::demi_largeur(0.0) == doctest::Approx(0.0));
    CHECK(Perspective::demi_largeur(1.0) == doctest::Approx(0.0));
    CHECK(Perspective::demi_largeur(0.5) > Perspective::demi_largeur(0.25));
    CHECK(Perspective::demi_largeur(0.5) > Perspective::demi_largeur(0.75));
}

TEST_CASE("ce qui est pres est plus grand") {
    CHECK(Perspective::echelle(0.9) > Perspective::echelle(0.5));
    CHECK(Perspective::echelle(0.5) > Perspective::echelle(0.1));
}

TEST_CASE("le cadre laisse voir moins d'unites de table au bord proche") {
    // `place_ecran` est la seconde borne de `poser_cartes` : depuis que la
    // table deborde de l'ecran, ce n'est plus toujours le feutre qui arrete
    // une rangee.
    CHECK(Perspective::place_ecran(0.9) < Perspective::place_ecran(0.3));
    CHECK(Perspective::place_ecran(0.5, 200) < Perspective::place_ecran(0.5, 0));
}

TEST_CASE("une carte posee est un quadrilatere en perspective") {
    const QPolygonF q = Perspective::quad_carte(0, 0.8, 100);
    REQUIRE(q.size() == 4);
    // L'ordre attendu par QTransform::quadToQuad : haut-gauche, haut-droit,
    // bas-droit, bas-gauche.
    CHECK(q[0].x() < q[1].x());
    CHECK(q[3].x() < q[2].x());
    CHECK(q[0].y() < q[3].y());
    // Le bord proche est plus large que le bord du fond : c'est la perspective.
    CHECK(q[2].x() - q[3].x() > q[1].x() - q[0].x());
}

TEST_CASE("la table deborde du cadre par le bas") {
    // Decide pour que la bande du bord proche reste large. La scene fait
    // 1600 x 900 : le bas du tapis tombe sous 900, et sa largeur remplit le
    // cadre.
    const QRectF tapis = Perspective::tapis();
    CHECK(tapis.bottom() > 900);
    CHECK(tapis.top() > 0);
    CHECK(tapis.width() >= 1600);
}
