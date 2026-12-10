# Glossário analítico (Ciclo 1)

Granularidade da capa: uma linha em `jusbr.processo` é o par **instituição + número CNJ**. A unique do banco é `(instituicao_id, numero_processo)`.

| Termo | Definição |
|---|---|
| Registro bruto | Linha persistida na tabela, como chegou da Pesquisa Jus BR. |
| Ocorrência institucional | O mesmo par único instituição/CNJ. Na prática coincide com o registro bruto enquanto a unique valer. |
| Processo único | `numero_processo` distinto no universo filtrado. |
| Processo compartilhado | CNJ com duas ou mais instituições **no mesmo universo**. |
| Processo exclusivo | CNJ com exatamente uma instituição no universo. |
| Ocorrências adicionais | ocorrências − processos únicos. **Não** é a quantidade de compartilhados: um CNJ em três bancos gera 2 adicionais e 1 compartilhado. |
| Associação institucional | Resultado da **pesquisa por CNPJ** na capa. Não comprova polo ativo/passivo. |
| Instituição cadastrada | Linha em `jusbr.instituicao`. |
| Instituição com dados | Cadastro com pelo menos uma ocorrência na capa **sem** filtro de assunto. |
| Instituição com dados no recorte | Cadastro com ocorrência **após** o filtro. |
| Dado ausente | Campo esperado e vazio (ex.: classe na estadual). |
| Dado não aplicável | Vazio esperado (ex.: UF na Justiça Federal). |

Contratos numéricos: `src/jusbr_analises/metricas.py`.
