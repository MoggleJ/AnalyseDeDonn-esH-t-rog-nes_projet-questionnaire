"""Génère un faux fichier de réponses (même format que l'export du formulaire) pour tester la chaîne.

    python tools/generer_exemple.py [nb_individus]  ->  data/exemple_reponses.csv
"""
import csv
import random
import sys
from pathlib import Path

QUESTIONS = [
    ("De quelle filière viens-tu ?", ["Licence", "Prépa intégrée", "Prépa scientifique", "BUT / DUT"], 1),
    ("Quelle sont tes matières préférées ?", ["Architecture Matériel", "PPP", "Anglais", "Physique", "Maths", "Eléctronique", "Informatique", "POO", "COO", "sport"], 3),
    ("As-tu un ordinateur portable personnel ?", ["Oui"], 1),
    ("Combien d'heures par jour joues-tu aux jeux-vidéo ?", ["0", "1", "2", "6"], 1),
    ("Qu'est ce-ce que tu recherches le plus dans un jeu vidéo ?", ["Histoire", "Jouer avec des amis", "Graphismes", "Gameplay", "Difficulté"], 2),
    ("As-tu déjà utilisé Linux en dehors des cours / travail ?", ["Oui", "Non"], 1),
    ("Programmes-tu parfois sur ton temps personnel ?", ["Oui", "Non"], 1),
    ("Quel est ton langage de programmation préféré ?", ["C", "Python", "Java", "Web (Php, javascript, css tout ca tout ca)", "WORDPRESS", "Scratch ?"], 2),
    ("Comment prends-tu des notes en cours ?", ["Sur papier / tablette numérique", "Sur ordinateur", "Tout dans la tête tkt"], 1),
    ("Quelle est ta position sur l'utilisation de l'IA dans l'apprentissage ?", ["Pour", "Neutre", "Contre"], 1),
    ("A quelle IA es-tu abonné ?", ["Aucune", "ChatGPT", "Claude", "Gemini"], 1),
    ("Qu'est-ce qui t'attire le plus dans une offre de travail ?", ["Sujet", "Salaire", "Renommé de l'entreprise"], 1),
    ("Quelle taille d'entreprise te correspond le mieux ?", ["~100 personnes", "10-15 personnes", "+1000 personnes", "<10 personnes"], 1),
    ("Si tu devais travailler à l'étranger, quel pays choisirais-tu ?", ["Canada", "Suisse", "luxembourg", "emirates", "Belgique"], 1),
    ("Quel sport pratiques-tu ?", ["Aucun", "Foot", "salle de sport / boxe", "Basket", "Musculation", "YOGA"], 1),
    ("Que penses-tu de cette interface ?", ["J'aime pas", "Ça fait l'affaire"], 1),
    ("Sujets d’actualité qui t’intéressent :", ["IA", "Espace", "Robots", "Voitures éléctriques", "Cybersécurité", "Jeux vidéo", "Streaming et plateforme video", "Smartphones", "Réalité virtuelle", "Santé"], 3),
    ("Quel est l'OS que tu utilises le plus ?", ["Ubuntu", "Windows"], 1),
    ("Quelle(s) entreprise(s) t'intéresse(nt) pour travailler après l'école ?", ["STMicroelectronics", "Thalès", "Airbus", "NAVAL", "Safran", "Meta / Google / Apple", "SNCF", "Covéa"], 3),
]


def main(n: int = 15, graine: int = 42) -> Path:
    random.seed(graine)
    chemin = Path(__file__).resolve().parent.parent / "data" / "exemple_reponses.csv"
    chemin.parent.mkdir(exist_ok=True)
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Horodateur", *[q for q, _, _ in QUESTIONS]])
        for i in range(n):
            ligne = [f"2026/11/{1 + i % 28:02d} 10:{i % 60:02d}:00"]
            for _, choix, max_choix in QUESTIONS:
                k = random.randint(1, min(max_choix, len(choix)))
                ligne.append(", ".join(random.sample(choix, k)))
            w.writerow(ligne)
    return chemin


if __name__ == "__main__":
    print(main(int(sys.argv[1]) if len(sys.argv) > 1 else 15))
