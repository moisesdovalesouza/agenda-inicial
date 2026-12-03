# Assistentes na Agenda Inicial

A listagem detalhada experimental vive no servidor compartilhado do Pacote
Inicial, em integracoes/pacote-inicial-mcp do repositório Termo Inicial. Confira
o [plano de integração](https://github.com/moisesdovalesouza/termoinicial/blob/9e888afb0e1ec4b26cd8a3b6f7608aefd30df1fe/integracoes/pacote-inicial-mcp/PLANO-DETALHES-E-EDICAO.md).

A Agenda sincroniza registros na tabela agendainicial_itens. A identidade é
a da conta autenticada. IDs de ambientes compartilhados usam o prefixo do
ambiente e o separador ~. A listagem experimental seleciona somente os eventos
pessoais já sincronizados, com campos do próprio registro. Eventos que vêm
diretamente do Google, arquivos, notas e dados que existam apenas em um
aparelho ficam fora. A página do evento abre pelo ID no estado da interface,
sem URL externa de item nas versões verificadas.

Em Configurações › Conexões, os controles de detalhes aparecem por assistente
quando a conta já autorizou os totais e o ambiente oferece a nova leitura.
É possível revogar os detalhes separadamente. Revogar o acesso aos totais
retira as duas permissões. A integração existente da Agenda aponta para
o servidor principal. A validação remota usa contas fictícias da Homologação.
