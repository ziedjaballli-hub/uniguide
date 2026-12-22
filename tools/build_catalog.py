"""Enrichit data/formations_raw.json -> data/formations.json
(traductions FR des filières / établissements, domaine, type de cursus, durée).
Usage : python build_catalog.py
"""
import json, re, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")

# ---------------------------------------------------------------- domaines
D = {
    "TECH": "Informatique & Numérique",
    "SANTE": "Santé & Médecine",
    "ING": "Ingénierie & Technologie",
    "ECO": "Économie, Gestion & Commerce",
    "ARTS": "Arts, Design & Communication",
    "ENV": "Agriculture, Environnement & Géosciences",
    "EDU": "Éducation & Social",
    "LET": "Lettres, Langues & Humanités",
    "DROIT": "Droit & Sciences politiques",
    "SCI": "Sciences fondamentales",
    "SPORT": "Sport & Activité physique",
    "TOUR": "Tourisme, Patrimoine & Culture",
}

def nz(s):
    """normalisation d'un libellé arabe (tatweel, hamza, espaces, séparateurs)"""
    s = s.replace("ـ", "")
    s = s.replace("الاجازة", "الإجازة")
    s = re.sub(r"\s*[:\-]\s*", "|", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

# ---------------------------------------------------------------- filières
# arabe (forme naturelle) : (français, domaine)
F = {
"الإجازة في علوم التصرف": ("Licence en Sciences de Gestion", "ECO"),
"الإجازة في الهندسة الميكانيكية": ("Licence en Génie Mécanique", "ING"),
"الإجازة في علوم الإعلامية": ("Licence en Sciences de l'Informatique", "TECH"),
"الإجازة في تكنولوجيات الإعلامية": ("Licence en Technologies de l'Informatique", "TECH"),
"الإجازة في العلوم الاقتصادية": ("Licence en Sciences Économiques", "ECO"),
"الإجازة في إعلامية التصرف": ("Licence en Informatique de Gestion", "TECH"),
"الإجازة في الإلكترونيك والكهروتقنية والآلية": ("Licence en Électronique, Électrotechnique et Automatique", "ING"),
"الإجازة في الهندسة الكهربائية": ("Licence en Génie Électrique", "ING"),
"الإجازة في هندسة نظم الإعلامية": ("Licence en Ingénierie des Systèmes Informatiques", "TECH"),
"الإجازة في الإنقليزية": ("Licence en Anglais", "LET"),
"الإجازة في الفرنسية": ("Licence en Français", "LET"),
"الإجازة في تكنولوجيات المعلومات والاتصالات": ("Licence en Technologies de l'Information et de la Communication", "TECH"),
"الإجازة في تصميم الفضاء": ("Licence en Design d'Espace", "ARTS"),
"الإجازة في تصميم المنتوج": ("Licence en Design de Produit", "ARTS"),
"مرحلة تحضيرية علمية": ("Cycle préparatoire scientifique", "SCI"),
"الإجازة في البيوتكنولوجيا": ("Licence en Biotechnologie", "SANTE"),
"الإجازة في العربية": ("Licence en Arabe", "LET"),
"الإجازة في تصميم الصورة": ("Licence en Design d'Image", "ARTS"),
"الإجازة في التربية والتعليم": ("Licence en Éducation et Enseignement", "EDU"),
"مرحلة تحضيرية مندمجة": ("Cycle préparatoire intégré", "ING"),
"الإجازة في الهندسة المدنية": ("Licence en Génie Civil", "ING"),
"الإجازة في الفنون التشكيلية": ("Licence en Arts Plastiques", "ARTS"),
"الإجازة في علوم الأحياء": ("Licence en Sciences Biologiques", "SCI"),
"الإجازة في الرياضيات التطبيقية": ("Licence en Mathématiques Appliquées", "SCI"),
"الإجازة في هندسة الأساليب": ("Licence en Génie des Procédés", "ING"),
"الإجازة في الكيمياء": ("Licence en Chimie", "SCI"),
"الإجازة في الرياضيات": ("Licence en Mathématiques", "SCI"),
"الإجازة في علوم الأحياء والبيئة": ("Licence en Sciences Biologiques et Environnement", "ENV"),
"الإجازة في الهندسة الطاقية": ("Licence en Génie Énergétique", "ING"),
"الإجازة في الإيطالية": ("Licence en Italien", "LET"),
"الإجازة في الفيزياء": ("Licence en Physique", "SCI"),
"مرحلة تحضيرية|بيولوجيا|جيولوجيا": ("Prépa Biologie – Géologie", "SCI"),
"الإجازة في القانون": ("Licence en Droit", "DROIT"),
"مرحلة تحضيرية|تكنولوجيا": ("Prépa Technologie", "ING"),
"الإجازة في الألمانية": ("Licence en Allemand", "LET"),
"الإجازة في علوم الأرض": ("Licence en Sciences de la Terre", "ENV"),
"الإجازة في علم الاجتماع": ("Licence en Sociologie", "EDU"),
"الإجازة في التاريخ": ("Licence en Histoire", "LET"),
"الإجازة في الجغرافيا": ("Licence en Géographie", "LET"),
"الإجازة في الموسيقى و العلوم الموسيقية": ("Licence en Musique et Musicologie", "ARTS"),
"الإجازة في الإسبانية": ("Licence en Espagnol", "LET"),
"الإجازة في الفيزياء و الطاقة": ("Licence en Physique et Énergie", "SCI"),
"الإجازة في علوم الحياة و الأرض": ("Licence en Sciences de la Vie et de la Terre", "SCI"),
"الإجازة في علوم التمريض|اناث": ("Licence en Sciences Infirmières (filles)", "SANTE"),
"الإجازة في علوم التمريض|ذكور": ("Licence en Sciences Infirmières (garçons)", "SANTE"),
"الإجازة في علوم وتقنيات الأغذية": ("Licence en Sciences et Techniques Alimentaires", "ENV"),
"الإجازة في الترجمة": ("Licence en Traduction", "LET"),
"الإجازة في الفلسفة": ("Licence en Philosophie", "LET"),
"الإجازة في الفنون و الوسائط": ("Licence en Arts et Médias", "ARTS"),
"الإجازة في علوم وتقنيات الأنشطة البدنية والرياضة": ("Licence en Sciences et Techniques des Activités Physiques et Sportives", "SPORT"),
"الإجازة في الفيزياء و الكيمياء": ("Licence en Physique-Chimie", "SCI"),
"الطب": ("Médecine", "SANTE"),
"الإجازة في التبنيج والإنعاش": ("Licence en Anesthésie-Réanimation", "SANTE"),
"الإجازة في التصوير الطبي والعلاج بالأشعة": ("Licence en Imagerie Médicale et Radiothérapie", "SANTE"),
"الإجازة في البيولوجيا الطبية": ("Licence en Biologie Médicale", "SANTE"),
"الإجازة في العلاج الطبيعي": ("Licence en Physiothérapie", "SANTE"),
"الإجازة في العلوم الفلاحية": ("Licence en Sciences Agronomiques", "ENV"),
"الإجازة في المحافظة على الممتلكات الثقافية و ترميمها": ("Licence en Conservation et Restauration des Biens Culturels", "TOUR"),
"الإجازة في المعلوماتية الحيوية": ("Licence en Bio-informatique", "TECH"),
"الإجازة في علوم الجيوماتيك التطبيقية": ("Licence en Sciences Géomatiques Appliquées", "ENV"),
"الإجازة في أدواتية قاعة العمليات الجراحية": ("Licence en Instrumentation de Bloc Opératoire", "SANTE"),
"الإجازة في علوم التوليد|قابلة": ("Licence en Sciences Obstétricales – Sage-femme", "SANTE"),
"الإجازة في الأنتروبولوجيا": ("Licence en Anthropologie", "EDU"),
"الإجازة في الكيمياء|بيولوجيا": ("Licence en Chimie-Biologie", "SCI"),
"الإجازة في علم النفس": ("Licence en Psychologie", "EDU"),
"الإجازة في التنشيط السياحي": ("Licence en Animation Touristique", "TOUR"),
"الإجازة في المسرح و فنون العرض": ("Licence en Théâtre et Arts du Spectacle", "ARTS"),
"المرحلة التحضيرية للغات والآداب|عربية": ("Prépa Langues et Lettres – Arabe", "LET"),
"المرحلة التحضيرية للغات والآداب|فرنسية": ("Prépa Langues et Lettres – Français", "LET"),
"المرحلة التحضيرية للغات والآداب|انقليزية": ("Prépa Langues et Lettres – Anglais", "LET"),
"الإجازة في السينما والسمعي البصري": ("Licence en Cinéma et Audiovisuel", "ARTS"),
"مرحلة تحضيرية مندمجة|رياضيات|فيزياء و إعلامية": ("Prépa intégrée Maths-Physique-Informatique", "ING"),
"الإجازة في الرعاية الصحية للطفل": ("Licence en Soins de Santé de l'Enfant", "SANTE"),
"الإجازة في علم الآثار": ("Licence en Archéologie", "TOUR"),
"الإجازة في الهندسة البيوطبية": ("Licence en Génie Biomédical", "SANTE"),
"الإجازة في الهندسة المائية والبيئة": ("Licence en Génie de l'Eau et de l'Environnement", "ENV"),
"الإجازة في السياحة": ("Licence en Tourisme", "TOUR"),
"الإجازة في العلوم الإسلامية": ("Licence en Sciences Islamiques", "LET"),
"الإجازة في الهندسة اللوجستية": ("Licence en Génie Logistique", "ECO"),
"الإجازة في علوم النقل": ("Licence en Sciences du Transport", "ECO"),
"الإجازة في الإلكتروميكانيك": ("Licence en Électromécanique", "ING"),
"الإجازة في الرعاية الصحية الإستعجالية والانعاش": ("Licence en Soins d'Urgence et Réanimation", "SANTE"),
"الإجازة في الميكاترونيك": ("Licence en Mécatronique", "ING"),
"الإجازة في علوم الإعلامية|البيانات الضخمة وتحليل البيانات": ("Licence en Informatique : Big Data et Analyse de Données", "TECH"),
"الإجازة في الطاقة والسلامة والبيئة": ("Licence en Énergie, Sécurité et Environnement", "ING"),
"الإجازة في هندسة النسيج": ("Licence en Génie Textile", "ING"),
"الإجازة في الجيوماتيك": ("Licence en Géomatique", "ENV"),
"الإجازة في التنشيط الشبابي": ("Licence en Animation Jeunesse", "EDU"),
"الإجازة في الوساطة والتنشيط الثقافي": ("Licence en Médiation et Animation Culturelle", "TOUR"),
"الإجازة في علم المتاحف و الوسائطية والتصرف في التراث": ("Licence en Muséologie, Médiation et Gestion du Patrimoine", "TOUR"),
"الإجازة في تسويق التراث": ("Licence en Marketing du Patrimoine", "TOUR"),
"المرحلة التحضيرية للعلوم الإنسانية|تاريخ": ("Prépa Sciences Humaines – Histoire", "LET"),
"المرحلة التحضيرية للعلوم الإنسانية|جغرافيا": ("Prépa Sciences Humaines – Géographie", "LET"),
"المرحلة التحضيرية للعلوم الإنسانية|فلسفة": ("Prépa Sciences Humaines – Philosophie", "LET"),
"الإجازة في الهندسة البيداغوجية والتقنيات المبتكرة": ("Licence en Ingénierie Pédagogique et Techniques Innovantes", "EDU"),
"البكالوريوس في إدارة الأعمال": ("Bachelor en Administration des Affaires", "ECO"),
"الإجازة في الجيوماتيك والبيئة والتهيئة": ("Licence en Géomatique, Environnement et Aménagement", "ENV"),
"الإجازة في الجيوبوليتيك و العلاقات الدولية": ("Licence en Géopolitique et Relations Internationales", "DROIT"),
"الإجازة في الآثار وتاريخ الفن": ("Licence en Archéologie et Histoire de l'Art", "TOUR"),
"الإجازة في الصحافة": ("Licence en Journalisme", "ARTS"),
"الإجازة في الاتصال": ("Licence en Communication", "ARTS"),
"الإجازة في الميديا والسرديات الرقمية": ("Licence en Médias et Récits Numériques", "ARTS"),
"الإجازة في التصرف الإلكتروني في المعلومات و الوثائق": ("Licence en Gestion Électronique de l'Information et des Documents", "TECH"),
"الإجازة في التوثيق وعلوم المكتبات والأرشيف": ("Licence en Documentation, Bibliothéconomie et Archives", "EDU"),
"الإجازة في التربية المختصة": ("Licence en Éducation Spécialisée", "EDU"),
"الإجازة في القانون الاجتماعي": ("Licence en Droit Social", "DROIT"),
"الإجازة في علوم الشغل": ("Licence en Sciences du Travail", "EDU"),
"الإجازة في الخدمة الاجتماعية": ("Licence en Service Social", "EDU"),
"الإجازة في الصحة والسلامة المهنية": ("Licence en Santé et Sécurité au Travail", "SANTE"),
"مرحلة تحضيرية مندمجة|رياضيات|فيزياء|كيمياء": ("Prépa intégrée Maths-Physique-Chimie", "ING"),
"الإجازة في الكيمياء|علم الأحياء": ("Licence en Chimie-Biologie", "SCI"),
"الإجازة في البيولوجيا|فيزياء": ("Licence en Biologie-Physique", "SCI"),
"المرحلة التحضيرية العلمية|فيزياء|كيمياء": ("Prépa scientifique Physique-Chimie", "SCI"),
"الإجازة في حفظ الصحة والسلامة والبيئة": ("Licence en Hygiène, Sécurité et Environnement", "ENV"),
"الإجازة في تقويم النطق والكلام": ("Licence en Orthophonie", "SANTE"),
"الإجازة في الآلات المقومة للأعضاء": ("Licence en Orthèses et Prothèses", "SANTE"),
"الإجازة في التغذية البشرية": ("Licence en Nutrition Humaine", "SANTE"),
"الإجازة في العلاج الوظيفي": ("Licence en Ergothérapie", "SANTE"),
"الإجازة في تحليلات الأعمال والاقتصاد": ("Licence en Analyse Économique et Business Analytics", "ECO"),
"الإجازة في لغة الإشارات": ("Licence en Langue des Signes", "EDU"),
"مرحلة تحضيرية مندمجة في الهندسة البيوطبية": ("Prépa intégrée en Génie Biomédical", "SANTE"),
"مرحلة تحضيرية مندمجة في هندسة بيوتكنولوجيات الصحة": ("Prépa intégrée en Ingénierie des Biotechnologies de la Santé", "SANTE"),
"الإجازة في البيوتكنولوجيا الطبية": ("Licence en Biotechnologie Médicale", "SANTE"),
"الإجازة في تركيب و إستعمال آلة سمع": ("Licence en Audioprothèse", "SANTE"),
"الإجازة في البيئة وتكنولوجيات المستدامة": ("Licence en Environnement et Technologies Durables", "ENV"),
"الهندسة المعمارية": ("Architecture", "ARTS"),
"الإجازة في علوم التربية": ("Licence en Sciences de l'Éducation", "EDU"),
"مرحلة تحضيرية مندمجة|كيمياء|بيولوجيا تطبيقية": ("Prépa intégrée Chimie – Biologie appliquée", "SCI"),
"الإجازة في الروسية": ("Licence en Russe", "LET"),
"الإجازة في الصينية": ("Licence en Chinois", "LET"),
"الإجازة في التعمير و التهيئة": ("Licence en Urbanisme et Aménagement", "ENV"),
"الإجازة في علوم البحار": ("Licence en Sciences de la Mer", "ENV"),
"الإجازة في إدارة الأنظمة البيولوجية والتنمية المستدامة": ("Licence en Gestion des Systèmes Biologiques et Développement Durable", "ENV"),
"الإجازة في الفندقة": ("Licence en Hôtellerie", "TOUR"),
"الإجازة في العلوم الشرعية": ("Licence en Sciences Religieuses (Charia)", "LET"),
"الإجازة في فنون وتقنيات التراث الإسلامي": ("Licence en Arts et Techniques du Patrimoine Islamique", "TOUR"),
"الإجازة في المالية الإسلامية": ("Licence en Finance Islamique", "ECO"),
"الإجازة في التهيئة والتصرف المستدام في المساحات الخضراء": ("Licence en Aménagement et Gestion Durable des Espaces Verts", "ENV"),
"الإجازة في البستنة المندمجة": ("Licence en Horticulture Intégrée", "ENV"),
"الإجازة في التكنولوجيات والإبتكارات في العلوم الفلاحية": ("Licence en Technologies et Innovations en Sciences Agronomiques", "ENV"),
"الإجازة في هندسة وتقنيات الصوت": ("Licence en Ingénierie et Techniques du Son", "ARTS"),
"الإجازة في تكنولوجيا وهندسة النقل واللوجستية": ("Licence en Technologie et Ingénierie du Transport et de la Logistique", "ECO"),
"مرحلة تحضيرية مندمجة|علمية": ("Prépa intégrée scientifique", "ING"),
"الإجازة في مبحث وتدريم القدم": ("Licence en Podologie", "SANTE"),
"الإجازة في التصوير والضوئيات": ("Licence en Photographie et Photonique", "ARTS"),
"الإجازة في الخرائطية ونظم المعلومات الجغرافية": ("Licence en Cartographie et Systèmes d'Information Géographique", "ENV"),
"الإجازة في صيانة التراث المادي وترميمه": ("Licence en Sauvegarde et Restauration du Patrimoine Matériel", "TOUR"),
"الإجازة في التكنولوجيات الحديثة في علوم الحياة": ("Licence en Technologies Modernes en Sciences de la Vie", "SANTE"),
"الإجازة في علوم البصر": ("Licence en Optique-Optométrie", "SANTE"),
"الإجازة في هندسة الصوت والتكنولوجيات الحديثة": ("Licence en Ingénierie du Son et Technologies Modernes", "ARTS"),
"الإجازة في الهندسة الصناعية": ("Licence en Génie Industriel", "ING"),
"الإجازة في الطبوغرافيا والتهيئة الترابية": ("Licence en Topographie et Aménagement du Territoire", "ENV"),
"الإجازة في علوم التغذية التطبيقية في الأداء الرياضي": ("Licence en Nutrition Appliquée à la Performance Sportive", "SPORT"),
"مرحلة تحضيرية مندمجة في الهندسة البيولوجية والبيوطبية": ("Prépa intégrée en Génie Biologique et Biomédical", "SANTE"),
"الإجازة في القياس و صيانة الأجهزة الطبية": ("Licence en Métrologie et Maintenance des Dispositifs Médicaux", "SANTE"),
"الإجازة في الهندسة المائية": ("Licence en Génie Hydraulique", "ENV"),
"الإجازة في التصرف في تكنولوجيات المعلومات والاتصال": ("Licence en Gestion des TIC", "TECH"),
"الإجازة في علوم المعلومات والاتصالات": ("Licence en Sciences de l'Information et de la Communication", "ARTS"),
"الإجازة في الإدارة الصناعية لمؤسسات النسيج والملابس": ("Licence en Management Industriel du Textile et de l'Habillement", "ING"),
"الإجازة في الهندسة الحرارية والطاقات المتجددة": ("Licence en Génie Thermique et Énergies Renouvelables", "ING"),
"طب الأسنان": ("Médecine Dentaire", "SANTE"),
"الصيدلة": ("Pharmacie", "SANTE"),
"الإجازة في بدائل الأسنان": ("Licence en Prothèse Dentaire", "SANTE"),
"المرحلة التحضيرية العلمية|رياضيات|فيزياء": ("Prépa scientifique Maths-Physique", "ING"),
"الإجازة في علوم المواد": ("Licence en Sciences des Matériaux", "SCI"),
"الإجازة في البيولوجيا التحليلية والتجريبية": ("Licence en Biologie Analytique et Expérimentale", "SCI"),
"الإجازة في التكنولوجيا الحيوية وتثمين الموارد البيولوجية": ("Licence en Biotechnologie et Valorisation des Bioressources", "SCI"),
"الإجازة في العلوم الأجهزة والقياس": ("Licence en Instrumentation et Mesure", "ING"),
"الإجازة في تقنيات الأغذية والحوكمة البيئية": ("Licence en Techniques Alimentaires et Gouvernance Environnementale", "ENV"),
"الإجازة في هندسة تكنولوجيات الصناعات الغذائية": ("Licence en Ingénierie des Technologies des Industries Alimentaires", "ENV"),
"الإجازة في التربية الدامجة والبيداغوجيا الرقمية": ("Licence en Éducation Inclusive et Pédagogie Numérique", "EDU"),
}
FN = {nz(k): v for k, v in F.items()}

# ---------------------------------------------------------------- établissements
def nk(s):
    s = s.replace("ـ", "")
    s = re.sub(r"[أإآى]", lambda m: "ا" if m.group() != "ى" else "ي", s)
    return re.sub(r"\s+", "", s)

E = [
("كلية العلوم الإنسانية والإجتماعية", "Faculté des Sciences Humaines et Sociales", "Faculté"),
("المعهد العالي للتنشيط الشبابي والثقافي", "Institut Supérieur de l'Animation Jeunesse et Culturelle", "Institut"),
("المعهد العالي للفنون الجميلة", "Institut Supérieur des Beaux-Arts", "Institut"),
("المعهد العالي للموسيقى و المسرح", "Institut Supérieur de Musique et de Théâtre", "Institut"),
("المعهد العالي للموسيقى", "Institut Supérieur de Musique", "Institut"),
("المعهد العالي للفن المسرحي", "Institut Supérieur d'Art Dramatique", "Institut"),
("المعهد التحضيري للدراسات الهندسية", "Institut Préparatoire aux Études d'Ingénieurs (IPEI)", "Prépa"),
("المعهد العالي للتصرف الصناعي", "Institut Supérieur de Gestion Industrielle", "Institut"),
("المعهد العالي للتصرف", "Institut Supérieur de Gestion (ISG)", "Institut"),
("المدرسة العليا للعلوم الإقتصادية والتجارية", "École Supérieure des Sciences Économiques et Commerciales (ESSECT)", "École"),
("المعهد العالي لمهن التراث", "Institut Supérieur des Métiers du Patrimoine", "Institut"),
("المعهد التحضيري للدراسات الأدبية والعلوم الإنسانية", "Institut Préparatoire aux Études Littéraires et en Sciences Humaines (IPELSH)", "Prépa"),
("المعهد العالي للدراسات التطبيقية في الإنسانيات", "Institut Supérieur des Études Appliquées en Humanités (ISEAH)", "Institut"),
("المعهد العالي للهندسة الرقمية", "Institut Supérieur d'Ingénierie Numérique", "Institut"),
("المعهد العالي للأعمال", "Institut Supérieur des Affaires", "Institut"),
("كلية الآداب والفنون والإنسانيات", "Faculté des Lettres, des Arts et des Humanités (FLAHM)", "Faculté"),
("معهد الصحافة وعلوم الإخبار", "Institut de Presse et des Sciences de l'Information (IPSI)", "Institut"),
("المعهد العالي للتوثيق", "Institut Supérieur de Documentation", "Institut"),
("المعهد العالي للتربية المختصة", "Institut Supérieur de l'Éducation Spécialisée", "Institut"),
("المعهد العالي للمحاسبة و إدارة المؤسسات", "Institut Supérieur de Comptabilité et d'Administration des Entreprises (ISCAE)", "Institut"),
("المدرسة العليا للتجارة", "École Supérieure de Commerce (ESCT)", "École"),
("المعهد الوطني للشغل والدراسات الإجتماعية", "Institut National du Travail et des Études Sociales (INTES)", "Institut"),
("المعهد العالي لفنون الملتميديا", "Institut Supérieur des Arts du Multimédia (ISAMM)", "Institut"),
("المدرسة العليا لعلوم و تكنولوجيات التصميم", "École Supérieure des Sciences et Technologies du Design (ESSTED)", "École"),
("المعهد العالي للبيوتكنولوجيا", "Institut Supérieur de Biotechnologie", "Institut"),
("المعهد العالي للرياضة و التربية البدنية", "Institut Supérieur du Sport et de l'Éducation Physique (ISSEP)", "Institut"),
("المدرسة العليا للإقتصاد الرقمي", "École Supérieure de l'Économie Numérique (ESEN)", "École"),
("المدرسة الوطنية للمهندسين", "École Nationale d'Ingénieurs", "École"),
("كلية العلوم الإقتصادية والتصرف", "Faculté des Sciences Économiques et de Gestion (FSEG)", "Faculté"),
("كلية العلوم القانونية والإقتصادية والتصرف", "Faculté des Sciences Juridiques, Économiques et de Gestion", "Faculté"),
("كلية العلوم القانونية والسياسية والإجتماعية", "Faculté des Sciences Juridiques, Politiques et Sociales", "Faculté"),
("كلية الحقوق والعلوم السياسية", "Faculté de Droit et des Sciences Politiques", "Faculté"),
("كلية الحقوق", "Faculté de Droit", "Faculté"),
("كلية الآداب والعلوم الإنسانية", "Faculté des Lettres et des Sciences Humaines", "Faculté"),
("كلية العلوم و التقنيات", "Faculté des Sciences et Techniques", "Faculté"),
("كلية العلوم", "Faculté des Sciences", "Faculté"),
("كلية طب الأسنان", "Faculté de Médecine Dentaire", "Faculté"),
("كلية الصيدلة", "Faculté de Pharmacie", "Faculté"),
("كلية الطب", "Faculté de Médecine", "Faculté"),
("المدرسة العليا لعلوم وتقنيات الصحة", "École Supérieure des Sciences et Techniques de la Santé (ESSTS)", "École"),
("المعهد العالي للعلوم الإنسانية", "Institut Supérieur des Sciences Humaines", "Institut"),
("المعهد العالي للتكنولوجيات الطبية", "Institut Supérieur des Technologies Médicales", "Institut"),
("المعهد العالي للاعلامية و تكنولوجيات الاتصال", "Institut Supérieur d'Informatique et des Technologies de la Communication", "Institut"),
("المعهد العالي للاعلامية و الملتميديا", "Institut Supérieur d'Informatique et de Multimédia", "Institut"),
("المعهد العالي للاعلامية و التصرف", "Institut Supérieur d'Informatique et de Gestion", "Institut"),
("المعهد العالي للاعلامية و الرياضيات", "Institut Supérieur d'Informatique et de Mathématiques", "Institut"),
("المعهد العالي للاعلامية", "Institut Supérieur d'Informatique", "Institut"),
("المعهد العالي للعلوم البيولوجية التطبيقية", "Institut Supérieur des Sciences Biologiques Appliquées", "Institut"),
("المعهد العالي للبيولوجيا التطبيقية", "Institut Supérieur de Biologie Appliquée", "Institut"),
("المعهد العالي لعلوم التمريض", "Institut Supérieur des Sciences Infirmières", "Institut"),
("المدرسة الوطنية للهندسة المعمارية و التعمير", "École Nationale d'Architecture et d'Urbanisme (ENAU)", "École"),
("المعهد العالي لإطارات الطفولة", "Institut Supérieur des Cadres de l'Enfance", "Institut"),
("المعهد الوطني للعلوم التطبيقية والتكنولوجيا", "Institut National des Sciences Appliquées et de Technologie (INSAT)", "Institut"),
("المعهد الوطني للتكنولوجيا والعلوم", "Institut National de Technologie et des Sciences", "Institut"),
("المدرسة العليا للفلاحة", "École Supérieure d'Agriculture (ESA)", "École"),
("المدرسة العليا للصناعات الغذائية", "École Supérieure des Industries Alimentaires (ESIAT)", "École"),
("معهد الدراسات العليا التجارية", "Institut des Hautes Études Commerciales (IHEC)", "Institut"),
("معهد الدراسات التجارية العليا", "Institut des Hautes Études Commerciales (IHEC)", "Institut"),
("المعهد العالي للغات التطبيقية و الاعلامية", "Institut Supérieur des Langues Appliquées et d'Informatique", "Institut"),
("المعهد العالي للغات", "Institut Supérieur des Langues", "Institut"),
("المعهد العالي للعلوم التطبيقية و التكنولوجيا", "Institut Supérieur des Sciences Appliquées et de Technologie (ISSAT)", "Institut"),
("المعهد العالي لتكنولوجيات البيئة والعمران والبنيان", "Institut Supérieur des Technologies de l'Environnement, de l'Urbanisme et du Bâtiment (ISTEUB)", "Institut"),
("المعهد العالي لعلوم البحار", "Institut Supérieur des Sciences de la Mer", "Institut"),
("المعهد العالي لعلوم و تكنولوجيات البيئة", "Institut Supérieur des Sciences et Technologies de l'Environnement (ISSTE)", "Institut"),
("المعهد العالي للدراسات السياحية والفندقية", "Institut Supérieur des Études Touristiques et Hôtelières", "Institut"),
("المعهد العالى للدراسات التحضيرية في البيولوجيا و الجولوجيا", "Institut Supérieur des Études Préparatoires en Biologie et Géologie (ISEPBG)", "Prépa"),
("المعهد العالي لتكنولوجيا المعلومات والإتصال", "Institut Supérieur des Technologies de l'Information et de la Communication", "Institut"),
("المعهد العالي لأصول الدين", "Institut Supérieur de Théologie (Ousoul Eddine)", "Institut"),
("المعهد العالي للحضارة الإسلامية", "Institut Supérieur de la Civilisation Islamique", "Institut"),
("المعهد العالي للعلوم الإسلامية", "Institut Supérieur des Sciences Islamiques", "Institut"),
("المعهد العالي للعلوم الفلاحية", "Institut Supérieur des Sciences Agronomiques", "Institut"),
("المعهد العالي للنقل واللوجستية", "Institut Supérieur du Transport et de la Logistique", "Institut"),
("المدرسة العليا للعلوم والتكنولوجيا", "École Supérieure des Sciences et de la Technologie (ESSTHS)", "École"),
("المعهد العالي للمالية و الجباية", "Institut Supérieur des Finances et de la Fiscalité", "Institut"),
("المعهد العالي لادارة الاعمال", "Institut Supérieur d'Administration des Affaires (ISAAS)", "Institut"),
("المدرسة الوطنية للإلكترونيك والإتصالات", "École Nationale d'Électronique et des Télécommunications (ENET'Com)", "École"),
("المعهد العالي للفنون و الحرف", "Institut Supérieur des Arts et Métiers", "Institut"),
("معهد الغابات والمراعي", "Institut Sylvo-Pastoral", "Institut"),
("المدرسة العليا للمهندسين", "École Supérieure des Ingénieurs", "École"),
("المعهد العالي للدراسات القانونية والسياسية", "Institut Supérieur des Études Juridiques et Politiques", "Institut"),
("المعهد العالي للدراسات القانونية", "Institut Supérieur des Études Juridiques", "Institut"),
("المعهد العالي لعلوم و تقنيات المياه", "Institut Supérieur des Sciences et Techniques des Eaux", "Institut"),
("المعهد العالي للمنظومات الصناعية", "Institut Supérieur des Systèmes Industriels", "Institut"),
("المعهد العالي للموضة", "Institut Supérieur de la Mode", "Institut"),
("المعهد العالي للرياضيات التطبيقية والإعلامية", "Institut Supérieur de Mathématiques Appliquées et d'Informatique", "Institut"),
("المعهد العالي لإدارة المؤسسات", "Institut Supérieur d'Administration des Entreprises", "Institut"),
("المعهد العالي للعلوم الاجتماعية والتربية", "Institut Supérieur des Sciences Sociales et de l'Éducation", "Institut"),
("المعهد العالي للدراسات التكنولوجية في المواصلات", "ISET de Radès – Communications", "ISET"),
("المعهد العالي للدراسات التكنولوجية", "Institut Supérieur des Études Technologiques (ISET)", "ISET"),
]
E = sorted([(nk(a), fr, t) for a, fr, t in E], key=lambda x: -len(x[0]))

VILLE_FR_DE = {"Tunis": "Tunis", "Ariana": "l'Ariana", "Ben Arous": "Ben Arous", "Manouba": "la Manouba"}

def etab_fr(ar, ville):
    k = nk(ar)
    for pref, fr, t in E:
        if k.startswith(pref):
            return fr, t
    return ar, "Établissement"

def classify(nm_ar, nm_fr):
    """durée & type de cursus"""
    if nm_fr in ("Médecine",): return "Médecine", 7
    if nm_fr == "Médecine Dentaire": return "Médecine dentaire", 6
    if nm_fr == "Pharmacie": return "Pharmacie", 6
    if nm_fr == "Architecture": return "Architecture", 5
    if nm_fr.startswith("Prépa") or nm_fr.startswith("Cycle préparatoire"): return "Cycle préparatoire", 2
    if nm_fr.startswith("Bachelor"): return "Bachelor", 3
    return "Licence", 3

def main():
    raw = json.load(open(os.path.join(DATA, "formations_raw.json"), encoding="utf8"))
    out, miss = [], collections.Counter()
    for r in raw:
        key = nz(r["filiere_ar"])
        fr, dom = FN.get(key, (None, None))
        if fr is None:
            miss[key] += 1
            fr, dom = r["filiere_ar"], "SCI"
        ef, et = etab_fr(r["etab_ar"], r["ville"])
        typ, duree = classify(r["filiere_ar"], fr)
        if et == "Prépa" and typ == "Licence": typ, duree = "Cycle préparatoire", 2
        if et == "ISET" and "Radès" not in ef:
            ef = "ISET de " + r["ville"]
        out.append(dict(
            id=r["code"], code=r["code"], univ=r["univ"],
            etab_ar=re.sub(r"\s+", " ", r["etab_ar"]).strip(), etab=ef, etab_type=et,
            filiere_ar=re.sub(r"\s+", " ", r["filiere_ar"].replace("ـ", "")).strip(), filiere=fr,
            domaine=dom, type=typ, duree=duree, ville=r["ville"], scores=r["scores"],
        ))
    out.sort(key=lambda x: (x["ville"], x["univ"], x["code"]))
    json.dump(dict(annee=2026, source="Guide d'orientation universitaire 2026 — dernier orienté par série (filières ayant atteint leur capacité)",
                   domaines=D, formations=out), open(os.path.join(DATA, "formations.json"), "w", encoding="utf8"),
              ensure_ascii=False, indent=1)
    print(len(out), "formations écrites")
    print("filières non traduites :", dict(miss))
    unk = collections.Counter(x["etab_ar"] for x in out if x["etab"] == x["etab_ar"])
    print("établissements non traduits :", dict(unk))

if __name__ == "__main__":
    main()
