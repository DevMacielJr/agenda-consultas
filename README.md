# Agenda de Consultas — API

API simples para cadastrar pacientes e agendar consultas médicas, feita com
**FastAPI** e testada com **pytest**.

Fiz este projeto para praticar o desenvolvimento de APIs em Python e,
principalmente, a escrita de testes automatizados.

## Funcionalidades

- Cadastrar, listar e buscar pacientes
- Agendar consultas de 30 minutos
- Cancelar consultas
- Listar as consultas de um dia, em ordem de horário

## Regras de negócio

| Regra | Exemplo |
|---|---|
| Não é possível agendar no passado | Agora são 09:00 → não dá para marcar às 08:30 de hoje |
| Só de segunda a sexta | Sábado e domingo são recusados |
| Só entre 08:00 e 18:00 | A última consulta possível começa às 17:30 |
| Um médico não pode ter duas consultas ao mesmo tempo | Dr. João às 10:00 bloqueia outra às 10:15 |
| Um paciente não pode estar em duas consultas ao mesmo tempo | Mesmo com médicos diferentes |
| Consultas "encostadas" são permitidas | 10:00–10:30 e 10:30–11:00 |
| Cancelar libera o horário | E não dá para cancelar duas vezes |

## Como rodar

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn app.main:app --reload
```

Abra **http://127.0.0.1:8000/docs** para ver e testar todas as rotas pelo navegador.

## Como testar

```bash
pytest -v
```

## Estrutura

```
app/
  modelos.py   # formato dos dados (Pydantic valida automaticamente)
  servico.py   # regras de negócio — Python puro, sem FastAPI
  main.py      # rotas HTTP; converte erros em respostas 404 / 422
tests/
  test_servico.py  # testes unitários das regras
  test_api.py      # testes de integração das rotas
```

## Decisões que tomei

- **Regras separadas da API.** O `servico.py` não conhece o FastAPI. Assim dá
  para testar as regras de forma rápida e isolada, e daria para trocar o
  framework sem reescrever a lógica.
- **Relógio injetável.** O serviço recebe uma função que diz "que horas são".
  Nos testes uso um horário fixo; sem isso, um teste como "não agenda no
  passado" poderia passar hoje e falhar amanhã.
- **Testes de valor-limite.** Testo exatamente 08:00 e 17:30 (aceitos) e
  07:59 e 17:31 (recusados), porque é nos limites que os bugs costumam aparecer.
- **Dados em memória.** Para manter o projeto simples. Os dados somem ao
  reiniciar o servidor.

## Próximos passos

- Salvar os dados em um banco PostgreSQL com SQLAlchemy
- Permitir duração de consulta variável
- Adicionar autenticação
- Rodar os testes automaticamente no GitHub Actions
