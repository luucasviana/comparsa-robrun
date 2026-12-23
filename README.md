# Comparsa

Tradutor de voz para ROB RUN. O Comparsa ouve o que os outros jogadores falam, traduz e mostra o texto numa janela. Também sugere respostas curtas, com a pronúncia, para você dizer com a sua própria voz.

Feito por @luucasviana. Apoio: Yowpi Tech.

<!-- só no TXT
Para acompanhar as novidades, siga @luucasviana no X: x.com/luucasviana
fim -->
<!-- só no GitHub -->
Para acompanhar as novidades, [siga @luucasviana no X](https://x.com/intent/follow?screen_name=luucasviana).

**Português** · [English](README.en.md) · [Español](README.es.md)

![O Comparsa traduzindo uma fala e sugerindo respostas](codigo-aberto/instalador/imagens/painel-pt.png)
<!-- fim -->

## O que você precisa

- Windows 11 de 64 bits. No Windows 10 deve funcionar, mas ainda não testamos.
- Internet e 1 GB livre no disco.
- Uma chave grátis do Google, que você pega no passo 2.

## 1. Instale

<!-- só no GitHub -->
1. Clique em [**Comparsa.zip**](https://github.com/luucasviana/comparsa-robrun/releases/latest/download/Comparsa.zip) para baixar. Se o navegador avisar que o arquivo não é baixado com frequência, escolha manter.
   <!-- fim -->
1. Feche o jogo.
1. Clique com o botão direito em **Comparsa.zip** e escolha **Extrair tudo**.
1. Na pasta que abrir, dê dois cliques em **Comparsa-Setup.exe**.
1. Se aparecer a tela "O Windows protegeu o computador", clique em **Mais informações** e depois em **Executar assim mesmo**. O aviso aparece porque o programa é novo e não tem assinatura digital paga.
1. Escolha o idioma, leia e aceite os termos, marque os atalhos que quiser e clique em **Instalar**.
1. No fim, clique em **Concluir**. O Comparsa abre sozinho.

Na primeira vez, ele baixa a parte que reconhece a fala (464 MB). Deixe a janela aberta até terminar. Enquanto baixa, siga para o passo 2.

## 2. Pegue a sua chave grátis do Google

A chave liga a inteligência artificial que traduz. A primeira tela do Comparsa já pede por ela.
<!-- só no GitHub -->
![A tela que pede a chave, com os três passos](codigo-aberto/instalador/imagens/chave-pt.png)

<!-- fim -->

1. Abra aistudio.google.com/apikey. O botão **Abrir**, na primeira tela, leva até lá.
1. Entre com a sua conta do Google e aceite os termos.
1. Copie a chave, que já aparece pronta. Se não aparecer nenhuma, clique em **Create API key** (criar chave de API).
1. Cole a chave no Comparsa e clique em **Conectar**. Uma chave nova pode levar até um minuto para funcionar.

Antes de usar, saiba que:

- O Google exige 18 anos. No plano grátis, ele pode ler as falas para melhorar os produtos dele.
- A chave é só sua. Não mande para ninguém e não mostre em live.
- Chave do Claude ou do GPT também serve. Cole do mesmo jeito, que o Comparsa reconhece. Esses dois são pagos.
- Sem chave, dá para usar as frases prontas e ler as falas em inglês, sem tradução.

## 3. Escolha o seu tom

Na segunda tela, escolha um dos três tons e clique em **Continuar**. O tom é a sua persona: o jeito como as respostas sugeridas falam por você. Vêm três prontos: Paz e amigo, Brincalhão e Direto. O passo 6 mostra como criar o seu.

## 4. Teste o som

Na terceira tela, clique em **Tocar fala de teste**. As barras se mexem e a tradução aparece. Se as barras ficarem paradas, o som está saindo por outro aparelho: escolha o fone certo no som do Windows.

Depois, clique em **Pronto, pode jogar**. O tradutor já fica ligado.

## 5. Use no jogo

- O que os outros falam aparece traduzido, em letra grande. Ao lado ou embaixo ficam as sugestões: clique em uma e leia em voz alta, do jeito que está escrito.
- Quer dizer outra coisa? Escreva em português, clique em **Traduzir** e leia.
- Nas próximas vezes, abra o Comparsa e clique em **Ligar tradutor**. Ctrl + Alt + X também liga e desliga, mesmo com o jogo na frente.
- Com dois monitores, a janela abre no segundo. Com um só, use Alt + Tab para ir do jogo para o Comparsa.
- Na engrenagem (**Ajustes**), você troca o seu idioma e o idioma deles.
- Para sair, feche a janela no X. O programa fecha inteiro.

## 6. Crie a sua persona

1. Clique na engrenagem (**Ajustes**), no alto da janela. Na linha **Tons**, clique em **Editar**.
1. Clique em **Criar tom**.
1. Dê um nome e conte como você fala nesse tom.
1. Clique em **Salvar**.

<!-- só no GitHub -->
![A tela de tons, com o nome e o jeito de falar preenchidos](codigo-aberto/instalador/imagens/tom-pt.png)

<!-- fim -->
Quanto mais concreto, melhores as respostas. Um exemplo:

> Jogo solo e sou tranquilo. Falo pouco, com educação, e deixo claro que não quero briga. Se alguém pedir ajuda, eu ajudo.

Salvar só guarda o tom. Para usar, volte à tela principal, clique no nome do tom, em cima das sugestões, e escolha o novo. É assim também que você troca de tom no meio do jogo.

## Se algo der errado

- **Não chega som nenhum do PC.** O jogo está tocando em outro aparelho. Clique em **Abrir o som do Windows** e escolha o fone que você usa.
- **Acabou o limite grátis de hoje.** O Google libera de novo no outro dia. A tela mostra a hora, e a tradução volta sozinha.
- **Não consegui preparar a parte que ouve.** Confira a internet e o espaço no disco. Depois, clique em **Tentar de novo**.
- **O Controle Inteligente de Aplicativos bloqueou o instalador.** Essa proteção do Windows 11 não abre programa sem assinatura digital, e nesse PC ainda não dá para instalar. Não desligue a proteção só por causa do Comparsa.
<!-- só no GitHub -->
- **Outro problema.** Aperte Windows + R, cole `%USERPROFILE%\.tradutor-voz` e aperte Enter. Abra um aviso em [Issues](https://github.com/luucasviana/comparsa-robrun/issues) e junte o arquivo `registro.txt`. Ele guarda só erros, nunca as falas, mas pode mostrar o seu nome de usuário do Windows.
<!-- fim -->
<!-- só no TXT
- Outro problema: aperte Windows + R, cole %USERPROFILE%\.tradutor-voz e aperte Enter. Mande o arquivo registro.txt para quem te passou o programa. Ele guarda só erros, nunca as falas.
fim -->

## O que o Comparsa faz e o que não faz

- Do jogo, ele só ouve o som que sai no seu PC. Não usa o microfone e não mexe em nada do jogo.
- A fala vira texto no seu próprio PC. O som não é gravado nem enviado.
- Para o serviço da sua chave vai só texto: as falas, o que você escreve, as respostas que escolhe e o seu tom. Enquanto está ligado, ele ouve tudo que toca no PC: a fala em outro idioma de uma chamada no Discord ou de um vídeo também vai.
- A sua chave fica criptografada no seu PC.
- Quando abre, ele olha no GitHub se saiu versão nova. Se saiu, aparece o botão **Atualizar** no alto da janela. Só quando você clica e confirma, ele baixa a versão nova, fecha, instala e abre de novo. A sua chave e as suas preferências continuam.

## E a Kefir?

O Comparsa é um projeto de fã, sem ligação com a Kefir, a empresa do ROB RUN. Ao construir a primeira versão, enviamos um e-mail à Kefir explicando que o programa não modifica o jogo e que a ajuda é só com o idioma. Ela foi informada e ainda não respondeu. Esperamos a resposta como uma formalização, para a comunidade usar com o apoio dela.

## Desinstalar

Abra as **Configurações** do Windows, entre em **Aplicativos** e depois em **Aplicativos instalados**. Procure o Comparsa, clique nos três pontinhos, depois em **Desinstalar**, e confirme. Ele pergunta se você quer apagar também a chave, as preferências e a parte que reconhece a fala.

<!-- só no GitHub -->
## Para quem programa

O código fica na pasta [codigo-aberto](codigo-aberto). A pasta [instalador](instalador) guarda o mesmo Comparsa.zip do passo 1.

- **Rodar pelo código:** instale o Python 3.12 e abra `codigo-aberto\iniciar.bat`. Ele cria um ambiente do Python em `%USERPROFILE%\.tradutor-voz\venv`.
- **Testar:** na pasta `codigo-aberto`, com o Python desse ambiente, rode `python -m unittest`.
- **Gerar o instalador:** na mesma pasta e com o mesmo Python, rode `python instalador/montar.py PASTA_DE_TRABALHO PASTA_DE_SAIDA`. Precisa do Inno Setup 7.

Código com licença [MIT](LICENSE). Veja também as [licenças de bibliotecas e fontes](codigo-aberto/LICENCAS.md) e os [termos de uso](codigo-aberto/instalador/termos/pt.md).
<!-- fim -->
<!-- só no TXT
O código é aberto, com licença MIT: github.com/luucasviana/comparsa-robrun
fim -->
