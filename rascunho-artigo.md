<!-- Rascunho completo para revisão do Edson. Números de 17/12/2026. -->

# A média do tempo de revisão engana: o que 15 mil pull requests mostram

Numa equipe de 11 a 30 pessoas, metade dos pull requests recebe a primeira revisão em até 10 horas. A média dá 55 horas. Quem diz "a revisão leva uns 2 dias" erra nos dois sentidos: o PR típico sai em menos de meio dia, e 1 em cada 10 passa de 5 dias.

Medi isso em 52 projetos abertos do GitHub, com 15.002 PRs de junho a novembro de 2026. O padrão se repete em todos os tamanhos de equipe: a média cai perto do P80.

![Espera pela primeira revisão por tamanho de equipe: P50, média e P80](espera_por_equipe.png)

## O que eu medi

A pergunta: quanto tempo um pull request espera até alguém olhar para ele pela primeira vez.

Para cada PR, medi as horas entre a abertura e a primeira revisão feita por outra pessoa. Revisão aqui é a revisão formal do GitHub (aprovar, pedir mudança ou comentar pela aba de revisão). Entraram só PRs que foram mesclados, abertos entre 1º de junho e 30 de novembro de 2026.

Três regras de limpeza:

1. PRs abertos por robôs (Dependabot, Renovate e afins) ficam de fora.
2. Revisões de robôs não contam. Isso pesou: no VS Code, 88% das primeiras revisões eram do revisor automático do Copilot, que responde em minutos. Sem esse filtro, a espera mediana do VS Code cairia de 1,1 h para 6 minutos.
3. A revisão do próprio autor não conta.

PRs mesclados sem nenhuma revisão formal ficam fora da conta de tempo. Eles aparecem só na proporção de PRs revisados de cada repositório.

## Por que não usar só os projetos famosos

A primeira versão usou React, Kubernetes e VS Code. Os números saem fáceis, mas não servem para quem tem uma equipe de 15 pessoas: nesses projetos, centenas de pessoas abrem PR e dezenas revisam. A fila funciona de outro jeito.

Por isso a análise principal usa uma amostra de projetos menores, com o tamanho da equipe medido nos próprios dados.

**Como a amostra foi escolhida**, com regras fixas, para eu não escolher a dedo:

- repositório de organização, não pessoal; nem fork, nem arquivado;
- com atividade depois de 15 de novembro de 2026;
- entre 100 e 1.500 PRs mesclados no período;
- busca em três faixas de estrelas (100 a 500, 501 a 2.000 e 2.001 a 10.000), para não ficar só com os mais conhecidos;
- candidatos embaralhados com semente fixa (42), parando em 80 repositórios.

Os 80 sorteados vão de 111 a 8.218 estrelas (mediana de 1.339) e de 100 a 1.495 PRs mesclados no período (mediana de 407).

**Tamanho da equipe** é o número de pessoas diferentes que abriram PR no período. As faixas: até 10, 11 a 30, 31 a 100 e mais de 100 pessoas.

**Cada repositório pesa igual.** Em cada faixa, o número mostrado é a mediana dos repositórios, não a soma de todos os PRs. Sem isso, um projeto com 1.500 PRs decidiria a faixa sozinho. Um repositório só entra se tiver pelo menos 40 PRs revisados; abaixo disso, o P80 de um repositório diz pouco.

**Por que P50, P80 e média.** O P50 é o PR típico: metade é revisada antes dele. O P80 é uma promessa que se cumpre 8 vezes em 10. A média entra para mostrar quanto ela se afasta dos dois quando há casos muito longos.

## Resultados

Dos 80 repositórios sorteados, 79 foram coletados (um falhou na coleta) e 52 tinham pelo menos 40 PRs revisados.

| Equipe | Repositórios | PRs | P50 | Média | P80 | P90 | Acima da média |
|---|---|---|---|---|---|---|---|
| até 10 pessoas | 7 | 818 | 8 h | 38 h | 39 h | 78 h | 23% |
| 11 a 30 | 30 | 8.826 | 10 h | 55 h | 57 h | 134 h | 22% |
| 31 a 100 | 13 | 3.763 | 15 h | 94 h | 86 h | 181 h | 24% |
| mais de 100 | 2 | 1.595 | 9 h | 116 h | 116 h | 390 h | 21% |

Em cada faixa, o número é a mediana dos repositórios.

### 1. A média cai perto do P80

Em todas as faixas, só 21% a 24% dos PRs passam da média. Ou seja, a média funciona como um P80 disfarçado: parece o caso normal, mas é quase o pior caso aceitável.

O motivo é o formato da espera. A maioria dos PRs é revisada rápido, e uns poucos ficam dias parados. Esses poucos puxam a média para cima. Nas três primeiras faixas, a média é 5 a 6 vezes o P50, o PR típico.

Os três projetos grandes que medi antes mostram o mesmo formato, com tamanhos e jeitos de trabalhar muito diferentes:

- React: P50 8 h, média 81 h, P80 60 h; 18% acima da média.
- Kubernetes: P50 28 h, média 147 h, P80 175 h; 24% acima da média.
- VS Code: P50 1,1 h, média 21 h, P80 6,9 h; 12% acima da média.

É o achado mais firme do estudo: aparece nos 52 projetos da amostra e nos 3 gigantes.

### 2. Equipe maior tende a esperar mais, mas o tamanho explica pouco

Nas três primeiras faixas, o P50 sobe de 8 h para 10 h e depois 15 h. O P80 sobe de 39 h para 57 h e 86 h. A tendência existe.

Só que a diferença dentro de uma mesma faixa é maior que entre faixas. Entre as equipes de 11 a 30 pessoas, o P80 vai de 24 h a 114 h, comparando o primeiro e o terceiro quartil. Duas equipes do mesmo tamanho podem esperar 5 vezes mais uma que a outra. O tamanho não explica sozinho. O que pesa mais fica fora destes dados: rotina de revisão, fuso, quanto do trabalho é voluntário.

### 3. Equipe pequena revisa de outro jeito

Nos projetos com até 10 pessoas, só 16% dos PRs passam por revisão formal no GitHub (mediana de 16 projetos). Em metade deles, menos de 20% dos PRs são revisados. Os 7 da tabela são justamente os que revisam pelo GitHub.

Isso não quer dizer que equipe pequena não revisa. É comum, e é o que faço na minha equipe, revisar em par ou com todos sentados juntos antes de subir o código. Nesse caso o PR vira só o registro de algo que já foi revisado, e esperar uma aprovação formal não faz sentido. Essa revisão não deixa rastro no GitHub, então a medida acima não serve para equipes assim.

## O que eu faço com isso

1. **Responda com dois números, não com a média.** Quando alguém perguntar quando o PR vai ser revisado, a resposta tem a forma "metade sai em 10 h; 8 em 10 saem em até 57 h", com os números da sua equipe. A pessoa fica sabendo o normal e o pior caso razoável.
2. **Meta de revisão no P80 da própria equipe.** Uma meta na média parece o caso normal, mas já é estourada por 1 em cada 5 PRs. Com a meta no P80, a equipe sabe de antemão que 2 em 10 passam dela. Um mês em que passam 4 em 10 mostra que algo mudou.
3. **Olhe a cauda, não a média.** Os PRs que passam do P80 são os que travam entregas. Um aviso do tipo "este PR já espera mais que 8 em cada 10" aponta direto para eles, e é ali que vale agir.

E um quarto, para equipe pequena: antes de perguntar quanto a revisão demora, decida como a equipe revisa. Se é em par ou em grupo antes de subir, essa é a revisão, e o PR não precisa esperar ninguém.

Para medir a sua equipe em vez de usar os meus números, o código no fim do texto roda em qualquer repositório, inclusive privado, com um token do GitHub.

## Limitações

- **Projeto aberto não é empresa.** Mesmo com repositórios de organização, parte da amostra pode ter voluntários, fuso horário espalhado e nenhuma meta de revisão. Uma equipe paga, no mesmo escritório, tende a revisar mais rápido. Os números servem de referência de formato (onde fica a mediana, quão longa é a cauda), não de meta.
- **Revisão fora do GitHub não aparece.** Aprovação por comentário (o `/lgtm` do Kubernetes), revisão em par, em grupo antes de subir ou por chamada de vídeo não conta como revisão formal. No Kubernetes, 2.232 PRs foram mesclados e só 1.584 tinham revisão formal. Nas equipes pequenas, esse é o caso mais comum.
- **Mostra relação, não causa.** Equipe maior e espera maior andam juntas nos dados. Não dá para dizer que crescer a equipe causa a espera.
- **Faixas com poucos projetos.** A faixa "até 10" tem 7 repositórios e a "mais de 100" tem 2. Servem de referência, não de conclusão.
- **Só PRs mesclados.** PRs fechados sem merge, ou ainda abertos, ficam de fora. Os que esperaram tanto que foram abandonados não entram, então a cauda real tende a ser ainda mais longa.
- **Horas corridas.** Fim de semana e feriado contam. Um PR aberto na sexta à noite e revisado na segunda cedo aparece com cerca de 60 h.
- **Tamanho da equipe é aproximado.** Contar quem abriu PR não conta quem só revisa. A equipe real que revisa pode ser maior ou menor.
- **Um período só.** Seis meses de 2026. Época de lançamento ou de férias muda a fila.
- **Primeira revisão não é revisão completa.** O tempo medido vai até alguém olhar pela primeira vez, não até o PR ser aprovado.

## Dados e código

Código e dados: [link do repositório pr-espera, quando o Edson decidir publicar]. Licença MIT. Para refazer:

    python amostra.py selecionar 2026-06-01 2026-12-01
    python amostra.py coletar 2026-06-01 2026-12-01
    python amostra.py analisar
