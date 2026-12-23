"""Onde o aluno está no plano, lido do banco para o círculo e para os textos.

Tudo aqui trabalha sobre `plano.etapas.all()` e `etapa.passos.all()`, então
quem já fez `prefetch_related("etapas__passos")` não paga consulta nenhuma a
mais. A situação fica guardada no próprio plano: a mesma tela pede o círculo
e os textos, e a conta não precisa ser refeita para cada um.
"""

from dataclasses import dataclass, field

from projetos.enso import Etapa as EtapaEnso
from projetos.models import Etapa, Passo, Plano

_FORA_DA_VEZ = (Passo.Status.CONCLUIDO, Passo.Status.BLOQUEADO)
_CACHE = "_situacao_cache"


@dataclass
class Situacao:
    etapas: list[EtapaEnso] = field(default_factory=list)
    etapa_atual: Etapa | None = None
    passo_atual: Passo | None = None

    @property
    def total_etapas(self) -> int:
        return len(self.etapas)

    @property
    def comecou(self) -> bool:
        """Se já há passo feito: decide entre "Começar" e "Continuar"."""
        return any(feitos for feitos, _, _ in self.etapas)

    @property
    def concluido(self) -> bool:
        return bool(self.etapas) and self.etapa_atual is None

    @property
    def etapa(self) -> str:
        """ "Etapa 2 de 3". O total é o de etapas, que não muda no meio do plano."""
        if self.etapa_atual is None:
            return ""
        return f"Etapa {self.etapa_atual.ordem} de {self.total_etapas}"

    @property
    def texto(self) -> str:
        """ "Etapa 2 de 3, passo 2.1". Nunca "passo 3 de 7": o total de passos
        cresce enquanto o aluno anda, e a conta pareceria andar para trás."""
        if self.concluido:
            return "Plano concluído"
        if self.passo_atual is None:
            return self.etapa
        return f"{self.etapa}, passo {self.passo_atual.numero}"


def _ler(plano: Plano) -> Situacao:
    situacao = Situacao()
    for etapa in plano.etapas.all():
        passos = list(etapa.passos.all())
        feitos = sum(1 for p in passos if p.status == Passo.Status.CONCLUIDO)
        situacao.etapas.append((feitos, len(passos), etapa.passos_prontos))
        completa = etapa.passos_prontos and passos and feitos >= len(passos)
        if situacao.etapa_atual is None and not completa:
            situacao.etapa_atual = etapa
        if situacao.passo_atual is None:
            situacao.passo_atual = next((p for p in passos if p.status not in _FORA_DA_VEZ), None)
    return situacao


def situacao(plano: Plano | None) -> Situacao:
    # `not plano`, e não `is None`: no template, `projeto.planos_ativos.0` de
    # uma lista vazia chega como string vazia.
    if not plano:
        return Situacao()
    guardada = plano.__dict__.get(_CACHE)
    if guardada is None:
        guardada = plano.__dict__[_CACHE] = _ler(plano)
    return guardada


def etapas_do_plano(plano: Plano | None) -> list[EtapaEnso]:
    """A lista que o círculo recebe: (concluídos, existentes, passos_prontos)."""
    return situacao(plano).etapas
