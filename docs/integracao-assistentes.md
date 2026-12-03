# Conectar assistentes (piloto)

A seção "Assistentes de IA" em Configurações fica oculta por padrão. Ela só aparece quando as três condições valem juntas:

- o HTML tem a meta `pacote-inicial-ia-consentimento` com o endereço HTTPS da tela `/conexoes/autorizar` do Termo Inicial (endereços de homologação, prévia ou localhost são recusados);
- a pessoa está na agenda pessoal, entrou com a conta Google e sincroniza direto pelo Supabase (pela ponte da rede do trabalho a seção não aparece);
- o banco confirma a elegibilidade da conta (`inicial_ia_elegibilidade('agenda')`).

ChatGPT e Claude são autorizados e revogados separadamente na tela do Termo Inicial. Nesta fase o assistente só recebe o total de registros pessoais já sincronizados: sem textos, ambientes compartilhados, anexos ou registros que existem só no aparelho, e sem gravação. A sincronização da Agenda não muda.

Não publicar a meta na `main` antes dos testes com contas fictícias (consentimento, isolamento, leitura e revogação nos dois assistentes) e da autorização do Moisés.
