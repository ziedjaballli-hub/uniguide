# Mettre UniGuide en ligne (pour que les élèves l'ouvrent sur téléphone)

## 1. Tester avec un téléphone, chez vous (gratuit, sans internet public)
Double-cliquez sur `lancer_telephone.bat`, notez l'adresse IPv4 affichée (ex. 192.168.1.20),
puis sur le téléphone (même Wi-Fi) ouvrez `http://192.168.1.20:8501`.
Fonctionne seulement tant que votre PC est allumé et la fenêtre ouverte.

## 2. Pour de vrais élèves : un lien public
Il faut héberger l'application sur un serveur. Étapes avec Streamlit Community Cloud (gratuit) :
1. Créez un compte sur github.com, puis un dépôt « uniguide » et envoyez-y le contenu du dossier
   (sans `uniguide.db` ni `.installe`).
2. Sur share.streamlit.io, connectez-vous avec GitHub, « New app », choisissez le dépôt, fichier principal `app.py`.
3. Vous obtenez un lien `https://....streamlit.app` à partager.
4. Sur le téléphone : ouvrir le lien, menu du navigateur → « Ajouter à l'écran d'accueil » : une icône apparaît comme une application.

### Attention : la base de données
Sur un hébergement gratuit, le fichier `uniguide.db` peut être effacé à chaque redémarrage :
les comptes et les vœux seraient perdus. Pour un usage réel, utilisez un hébergeur avec disque persistant
(définissez alors la variable `UNIGUIDE_DB` vers ce disque) ou une base externe (changement du fichier `core/db.py`).
Pour une démonstration ou un test avec quelques élèves, le mode gratuit suffit.
