# Dragão Py

Jogo estilo Flappy Bird feito em **Python + Pygame**. Todos os gráficos, sons e músicas são gerados
por código: não existe nenhum arquivo de imagem ou áudio no projeto, então não há caminho de arquivo
que possa quebrar.

![Gameplay do Dragão Py](docs/gameplay.gif)

**[Jogar no navegador](https://britokaue931-tech.github.io/jogo-dragao-kaue-possidio/)**

## Decisões técnicas

- Gráficos e sons gerados por código, sem arquivos externos.
- Simulação com passo fixo, independente da taxa de quadros.
- Cache de sprites, brilhos e textos para evitar trabalho a cada quadro.
- Testes, versão web e executável Windows gerados pelo GitHub Actions.

## Como rodar

```bash
pip install -r requirements.txt
python main.py
```

Funciona no Windows 10/11 (testado em Python 3.12 com Pygame 2.6; o código evita recursos exclusivos
de versões novas do Python). Se o computador não tiver placa de som, o jogo roda mudo.

## Novidades da versão 3 (remasterização)

**Visual** — cenário com 5 camadas de paralaxe (montanhas nevadas, cidade, colinas, árvores, arbustos)
pintadas conforme o clima; pássaros ao longe, folhas ao vento e vaga-lumes; sombras suaves (no chão e
nos canos), brilhos de luz em fogo, poderes e inimigos; partículas, anéis de impacto, confete, congelamento
curto nos impactos, câmera lenta ao morrer e transições suaves (fade e íris) entre as telas. Cada habilidade tem o seu efeito:
língua ondulada do Sapo, fios fantasmagóricos do Fantasma e rastro de névoa na fase, garras douradas e olho giratório da Coruja,
anel de fogo duplo da Fênix, espinhos e bolha do Baiacu, laser com núcleo branco e relógio de câmera lenta do Robô, anel de geada do Dragão e rastro do Gato Ninja.

**Interface** — menu principal com botões animados, tela "Como jogar", tela de preparar partida (personagem, modo,
dificuldade e desafio), configurações, pausa com opções, HUD novo (placar, desafio, vidas e escudos,
energia das habilidades, efeitos ativos, combo, vento, aviso de clima), game over animado, tela de vitória
e avisos (toasts) para conquistas, missões e desbloqueios. Funciona com mouse, toque e teclado.

**Áudio** — volume de música e de efeitos independentes, 3 trilhas (menu, jogo e chefe) com transição suave
entre elas, sons de menu, jingles de vitória e derrota, música mais baixa na pausa.

**Jogabilidade** — 3 inimigos novos (mergulhador com aviso, fogo-fátuo teleguiado e as hélices já existentes),
chefes diferentes em cada fase da campanha e **vitória** ao derrotar o 3º chefe do modo Aventura.

**Desempenho e qualidade** — qualidade gráfica BAIXA/MÉDIA/ALTA nas configurações, limite de partículas,
cache de brilhos/sombras/textos/sprites girados, vinheta pré-renderizada, limite de tempo por quadro e
simulação com passo fixo (delta time).

## Personagens (9)

| Personagem | Habilidade | Como desbloquear |
|---|---|---|
| Dragão | Escudo automático, sopro explosivo e, com 2 cargas, sopro gélido (`Q`) que congela o mundo | livre |
| Sapo | Língua que puxa estrelas, golpe de língua que destrói inimigos e fere o chefe, e bolha que salva do chão | livre |
| Pássaro | Ultra-dash (fere o chefe e quebra obstáculos) e planeio (segure o pulo) | livre |
| Fantasma | Atravessa canos por 2,2 s e lança um espectro que fere o chefe | 15 pontos numa partida |
| Coruja | Visão noturna (mostra a rota pelas próximas aberturas) e garra que fere o chefe | 25 estrelas no total |
| Fênix | Pulso solar; renasce uma vez por partida | 30 pontos com o Dragão |
| Baiacu | Modo mini (hitbox menor) e espinhos que ferem o chefe | derrotar 1 chefe |
| Gato Ninja | Salto-sombra até a próxima abertura | 3 desafios concluídos |
| Robô | Câmera lenta e laser que fere o chefe | 25 partidas jogadas |

## Modos

Original · **Aventura** (canos móveis, morcegos, mergulhadores, fogos-fátuos, hélices, raios, lava, neve e um
chefe a cada 100 pontos; 3 chefes = vitória; todo personagem consegue ferir o chefe com a sua habilidade) · Zen · Diário (mesma fase para todos no dia) · Fantasma
(corra contra o seu melhor voo) · Duplo (2 jogadores, cada um com o seu personagem).

## Controles

| Tecla | Ação |
|---|---|
| Espaço / ↑ / W / toque | Pular (segurar com o Pássaro: planar) |
| E / botão redondo | Habilidade (Dragão: `Q` = sopro gélido, só no teclado) |
| P / Esc | Pausar / voltar |
| ↑ ↓ ← → Enter | Navegar nos menus |
| V, G, C, B | Na seleção: personagem, modo, desafio; `B` abre a loja |
| M, N | Som, música |
| ← → (no Duplo, na vez do jogador 2) | Escolher o personagem do jogador 2 |
| H, O, I | Alto contraste, efeitos reduzidos, IA |
| F11 | Tela cheia |

Com **controle** (padrão Xbox; pode ser conectado antes ou depois de abrir o jogo):

| Botão | Ação |
|---|---|
| A | Pular, confirmar nos menus e planar (Pássaro) |
| X | Habilidade |
| B / Start | Pausar e voltar (Start também continua) |
| Y | Loja (nos menus) |
| Direcional / analógico esquerdo | Navegar nos menus (durante a partida só o A pula) |

A tela **AJUDA** do menu principal (ou o botão "Como jogar") mostra estes comandos e algumas dicas.

## Estrutura

```
main.py        ponto de entrada
game.py        classe Game: estados, partida e laço principal
input_control.py  teclado, mouse, toque e controle
scoring.py     pontuação, estrelas, desafios, recordes e fim de partida
powers.py      ativação e atualização das habilidades
render.py      desenho do mundo e dos efeitos
fx.py          rastro, linhas de vento, poeira do pulo e explosões de brilho
screens.py     menu, seleção, configurações, ajuda, pausa, vitória, game over e HUD
ui.py          botões, sliders, seletores, páginas de menu, avisos e transições
gamepad.py     controle: botões, D-pad e analógico viram as teclas equivalentes
lighting.py    brilhos, sombras, anéis e vinheta (tudo em cache)
abilities.py   habilidades, power-ups, golpes, chefe e efeitos de habilidade
hazards.py     inimigos, obstáculos, power-ups e chefes
entities.py    personagem, canos, partículas, anéis, confete, chão e fundo com paralaxe
characters.py  sprites dos personagens novos, skins e chapéus
hub.py         loja, missões, conquistas, personagens e estatísticas
progress.py    moedas, loja, missões, conquistas e desbloqueios
storage.py     recordes, preferências e perfil em JSON (~/.flappy_py_highscore.json)
audio.py       efeitos, trilhas e mixagem (volumes separados, crossfade)
assets.py      sprites do cenário e fontes
config.py      todas as constantes ajustáveis (qualidade, UI, balanceamento)
tests/         testes automáticos
```

## Testes

```bash
python -m unittest discover -s tests -v
```

Rodam sem janela e sem som, e usam uma pasta temporária (não mexem nos seus recordes).

## Navegador (pygbag)

O laço principal é `async`, não usa threads e o botão "Sair"/tela cheia somem quando o jogo detecta o
navegador.

Testado no Chrome com emulação de iPhone 13 e CPU 4× mais lenta (não em aparelho real; o Safari/iPhone ainda não foi
testado). No navegador o jogo gera o áudio aos poucos (um som por quadro), usa 22 kHz com buffer maior, retoma o áudio
ao toque e começa com a qualidade gráfica em BAIXA (a escolha salva nas configurações continua valendo). Se o som não
sair no iPhone, confira também a chave de silêncio do aparelho, que silencia o áudio do navegador.

## Salvamento

Os recordes e o perfil das versões anteriores continuam valendo: o mesmo arquivo `~/.flappy_py_highscore.json`
é lido normalmente e as preferências novas (volumes, qualidade, tela cheia...) são acrescentadas a ele.

Se o jogo travar por um erro inesperado, o traceback é anexado em `~/.flappy_py_crash.log` (útil para relatar o problema).
