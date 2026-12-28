from django.db.models import Count, Q
from .models import Panier, Categorie, ListeSouhaits, Produit

def panier_context(request):
    panier = None
    nombre_articles = 0
    souhaits_ids = []

    if request.user.is_authenticated:
        try:
            panier = Panier.objects.get(utilisateur=request.user)
        except Panier.DoesNotExist:
            pass
        
        # Récupérer tous les IDs des produits dans la wishlist
        souhaits_ids = list(ListeSouhaits.objects.filter(utilisateur=request.user).values_list('produit_id', flat=True))
    else:
        session_key = request.session.session_key
        if session_key:
            try:
                panier = Panier.objects.get(session_id=session_key)
            except Panier.DoesNotExist:
                pass

    if panier:
        nombre_articles = sum(article.quantite for article in panier.articles.all())

    # Arbre des catégories pour le menu déroulant (racines + sous-catégories)
    toutes = list(Categorie.objects.annotate(
        nb=Count('produitcategorie__produit', filter=Q(produitcategorie__produit__statut=True), distinct=True)
    ).order_by('nom'))
    enfants = {}
    for c in toutes:
        if c.categorie_parente_id:
            enfants.setdefault(c.categorie_parente_id, []).append(c)
    for c in toutes:
        c.visuel = c.url_visuel()
    categories_arbre = []
    for c in toutes:
        if c.categorie_parente_id:
            continue
        ids = [c.id] + [e.id for e in enfants.get(c.id, [])]
        produits = []
        for p in Produit.objects.filter(statut=True, categories__id__in=ids).distinct().order_by('-id').prefetch_related('images')[:10]:
            imgs = list(p.images.all())
            img = next((i for i in imgs if i.est_principale), imgs[0] if imgs else None)
            p.visuel = img.url_image.url if img else None
            produits.append(p)
        categories_arbre.append({'cat': c, 'enfants': enfants.get(c.id, []), 'produits': produits})

    return {
        'categories_arbre': categories_arbre,
        'nombre_articles_panier': nombre_articles,
        'categories_menu': Categorie.objects.all(),
        'souhaits_ids': souhaits_ids, # 👈 Ajouté ici
    }