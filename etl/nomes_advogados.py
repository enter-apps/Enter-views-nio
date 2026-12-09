"""Tratamento de nomes de advogados da parte autora (Ofensores e rede de mercado).

Regras (Gabrieli, 09/12/2026):
- normalizar o nome (sem acento, minúsculo, espaços/tabs colapsados) e separar o texto sujo do e-law
  ("NOME - OAB RJ123 - CPF ... (ADVOGADO)", "X registrado(a) civilmente como Y");
- descartar advogados que representam a Nio ou os escritórios parceiros (a JAPI às vezes os lê como advogado adverso);
- "NÃO HÁ"/vazio/"SEM ADVOGADO" no e-law continua "NÃO HÁ", mesmo que a JAPI traga um nome da lista;
- se o advogado tiver o mesmo nome do autor (parte_adversa), é a própria parte: "NÃO HÁ".
Casamento só por NOME COMPLETO normalizado (nunca por sobrenome); variantes entram como apelidos explícitos.
Os ofensores dos dossiês (Guilherme Correia Evaristo, Tânia Cristina Xisto Timóteo, Adonias Pereira Barros Junior) NÃO estão na lista.
"""
import difflib
import re
import unicodedata

# Nio (procuradores e diretores), Malta, Fragata e Antunes, Miranda Mafra.
EXCLUIDOS = [
    "Livia Regina Saab Araujo", "Alexys Campos Lazarou", "Erica Braga Vieira", "Luiz Guilherme Rossi",
    "Luiz Guilherme de Souza Silva", "Fernanda Elias Ribeiro de Souza Rocha", "Isabella Teixeira Araújo Costa",
    "Luísa Pedrosa Moraes", "Giovanna Weingrill de Marco", "Erik Telles Maeda", "Tiago Victor Mota",
    "Paula de Araújo Martins", "Marcio Henrique Bonomi Fabbris", "Luiz Augusto Peixoto Junior", "Talita Caliman",
    "Alberto Emanuel Albertin Malta", "Maria Eduarda Amaral", "Isabella Teixeira", "Luisa Nogueira Pimentel",
    "Felipe Ribeiro", "Ana Vogado",
    "Francisco Antônio Fragata Junior", "Andressa de Barros Figueredo", "Fabiano Costa da Rocha Azevedo",
    "Carolina Vilas Boas Nogueira", "Ricardo da Costa Alves", "Ryhan Oliveira Barcelos", "Mario Gregório Barz Junior",
    "Luis Carlos Monteiro Laurenço", "Pedro Miranda de Oliveira",
    # Escritórios da defesa da Nio (09/12/2026, Gabrieli): advogados e bancas que a JAPI lê como parte autora.
    "Gianmarco Costabeber", "Eny Bittencourt", "Eny Ange Soledade Bittencourt de Araujo", "Roberto Dorea Pessoa",
    "Denner B. Mascarenhas Barbosa", "Denner de Barros e Mascarenhas Barbosa",
    "Deise Queiroz de Oliveira", "Paulo Diniz", "Breno Paiva Penteado", "Ageu Brisdo Machado", "Bruna Tavares",
    "Souto Correa Advogados", "Serur Advogados", "Queiroz Cavalcanti Advocacia", "Queiroz Cavalcanti Advocacia (QCA)",
    "Gondim Advogados", "Freire Gerbasi Advogados", "Pessoa e Pessoa Advogados",
    "Daniel Falcão Hazin", "Bruna Correia Silva", "Patricia Nabinger", "Bruno Castro",
    "Mariana Azevedo Cunha Longo", "Catarina Faria", "Tito Gabriel",
]

_SEM_ADVOGADO = {"nao ha", "nao ha advogado", "sem advogado", "nao informado", "nao possui", "0", "00", "000", "0000"}


def normalizar(raw):
    s = unicodedata.normalize("NFD", raw or "")
    s = re.sub(r"[̀-ͯ]", "", s).lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def limpar_nome(raw):
    """Devolve (nome, oab_do_texto|None): tira OAB/CPF/(ADVOGADO) e fica com o nome registrado."""
    s = re.sub(r"\s+", " ", raw or "").strip()
    if not s:
        return "", None
    oab = None
    m = re.search(r"\bOAB[\s:]*([A-Z]{2})?\s*([0-9.]+[A-Z]?)", s, re.I)
    if m:
        oab = re.sub(r"\D", "", m.group(2)) or None
    s = re.split(r"\s+-\s+(?:OAB|CPF)\b", s, maxsplit=1, flags=re.I)[0]
    s = re.sub(r"\s*\((?:ADVOGADO|ADVOGADA)\)\s*$", "", s, flags=re.I)
    s = re.split(r"\s+registrad[oa]\(a\)\s+civilmente\s+como\s+", s, maxsplit=1, flags=re.I)[0]
    return s.strip(), oab


def sem_advogado(raw):
    return normalizar(limpar_nome(raw)[0]) in _SEM_ADVOGADO or not normalizar(raw)


_EXC = {normalizar(n) for n in EXCLUIDOS}


def excluido(raw):
    return normalizar(limpar_nome(raw)[0]) in _EXC


def mesmo_que_autor(advogado, autor):
    a, b = normalizar(limpar_nome(advogado)[0]), normalizar(autor)
    return bool(a) and a == b


# ---- comparação branda de nomes (divergência e-law × JAPI) -------------------------------------------------------------
# Aceita abreviações ("Marcelo Giovani B. Maia"), nomes do meio/sobrenomes a menos ("Aline Bastos"), "Jr"/"Júnior" e
# um erro de digitação por nome ("Baccon"/"Bacon", "Luiz"/"Luis"). Não é usada para agrupar advogados, só para decidir
# se o e-law e a JAPI falam da mesma pessoa.
_STOP = {"de", "da", "do", "dos", "das", "e"}
_SUFIXOS = {"jr": "junior", "jnr": "junior"}


def _toks(raw):
    s = unicodedata.normalize("NFD", raw or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower().replace(".", " ")
    out = [t for t in re.sub(r"[^a-z0-9 ]", " ", s).split() if t not in _STOP]
    return [_SUFIXOS.get(t, t) for t in out]


def _dist1(a, b):
    """Distância de edição <= 1 (troca, falta ou sobra de uma letra)."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    a, b = (a, b) if len(a) < len(b) else (b, a)
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def _tok_igual(a, b):
    """Devolve 0 (diferente), 1 (igual ou inicial) ou 2 (parecido, com um erro de digitação)."""
    if a == b:
        return 1
    if (len(a) == 1 or len(b) == 1) and a[0] == b[0]:
        return 1
    if min(len(a), len(b)) >= 4 and (_dist1(a, b) or difflib.SequenceMatcher(None, a, b).ratio() >= 0.8):
        return 2
    return 0


def nomes_parecidos(a, b):
    ta, tb = _toks(a), _toks(b)
    if not ta or not tb:
        return False
    s, l = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    if len(s) < 2:
        return False
    usados, achou, aprox = set(), {}, 0
    for k, t in enumerate(s):
        for i, u in enumerate(l):
            if i not in usados:
                r = _tok_igual(t, u)
                if r:
                    usados.add(i); achou[k] = i; aprox += (r == 2)
                    break
    if len(achou) < 2 or len(achou) / len(s) < 0.75 or aprox > 1:
        return False
    ult = len(s) - 1
    return (achou.get(0) == 0) or (achou.get(ult) == len(l) - 1) or (0 in achou and ult in achou)
