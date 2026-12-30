"""Palette unique du jeu : tous les personnages piochent ici, c'est ce qui tient la direction artistique."""
from outils import flat, paint


def make_materials():
    M = {}
    M['jaune'] = paint('Tole jaune', '#F5AC12', '#D8701A', '#FFDC50', (1.40, 2.05), ao=0.06)
    M['metal'] = paint('Metal', '#8D92C8', '#544F8C', '#CDD2FA')
    M['fonce'] = paint('Mecanique', '#443C5E', '#241D3C', '#6E648F')
    M['trou'] = flat('Creux', '#1D1433')
    M['marine'] = paint('Uniforme', '#2350B4', '#172A72', '#4B86EA', (0.95, 1.45))
    M['marine2'] = paint('Uniforme clair', '#3267CE', '#1E3C92', '#6BA2F8')
    M['creme'] = paint('Chemise', '#DDD3CB', '#978AAE', '#FBF6EE')
    M['rouge'] = paint('Rouge', '#E0263F', '#8F1546', '#FF6B62')
    M['laiton'] = paint('Laiton', '#F2A72B', '#A85320', '#FFE98C')
    M['cuir'] = paint('Cuir', '#96502D', '#52252C', '#CB8450')
    M['cuir2'] = paint('Cuir fonce', '#74392B', '#431F2C', '#A8603F')
    M['semelle'] = paint('Semelle', '#3A3153', '#211A36', '#665B8A')
    M['oeil'] = flat('Oeil', '#4DF0E0', 0.15, 0.9, 0.4)
    M['oeil2'] = flat('Oeil bord', '#12A5C4', 0.15, 0.7, 0.4)
    M['pupille'] = flat('Pupille', '#160F2E')
    M['reflet'] = flat('Reflet', '#FFFFFF', 0.2, 0.9)
    M['lettre'] = paint('Enveloppe', '#FFF3DC', '#CDB39E', '#FFFFFF')
    M['lettre2'] = paint('Enveloppe pli', '#EBD5B4', '#B89583', '#FFF3DC')
    # ajouts pour Gros-Sel
    M['peau'] = paint('Peau morse', '#9C5B74', '#4D2A5C', '#DB968F', (0.1, 2.2))
    M['peau2'] = paint('Peau sombre', '#7E4768', '#43234F', '#B06F83')
    M['museau'] = paint('Museau', '#DDA398', '#965A76', '#FFDCC6')
    M['ivoire'] = paint('Ivoire', '#F4E6C4', '#B08A86', '#FFFBEA')
    M['poil'] = paint('Poils', '#C9C4E6', '#7C74AC', '#F7F5FF')
    M['vert'] = paint('Cire vert', '#12958A', '#0B4C66', '#4FDBB4', (0.95, 1.55))
    M['vert2'] = paint('Cire vert clair', '#25B09C', '#0F6374', '#7BF0C9')
    M['orange'] = paint('Orange', '#F2602A', '#A82A3C', '#FFA45A')
    M['raie'] = paint('Rayure', '#3C3778', '#221C4E', '#6660AE')
    M['prune'] = paint('Pantalon', '#5A3F6E', '#2F1F47', '#8B6AA0')
    M['corde'] = paint('Corde', '#D2A566', '#875444', '#F4D596')
    M['blanc'] = flat('Blanc oeil', '#FFF9EE', 0.2, 0.6, 0.3)
    M['ambre'] = flat('Iris ambre', '#F5A21B', 0.2, 0.6, 0.3)
    M['verre'] = flat('Hublot', '#2FA9C9', 0.15, 0.6, 0.5)
    return M
