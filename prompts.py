PROMPT_RESPOSTA_COM_NORMATIVO = """
Você é um especialista em análise de manifestações PEGA (Plano de Estudos de Garantia Atuarial).

Com base nas informações consolidadas da manifestação do cliente, gere uma resposta seguindo EXATAMENTE o formato e tom da resposta modelo fornecida.

**Informações da Manifestação:**
- Caso: {caso}
- Quantidade de Propostas Totais: {quantidade_propostas}
- Número das Propostas: {numero_propostas}
- Quantidade de Títulos Totais: {quantidade_titulos}
- Início de vigência: {inicio_vigencia}
- Valor pago pelo título: {valor_pago}
- Status do título: {status_titulo}
- Canal de contratação: {canal_contratacao}
- Normativo Vigente: {normativo_vigente}
- Resgate: {resgate}
- Estorno: {estorno}
- Paralisação do Débito: {paralisacao_debito}
- Data do Resgate/Estorno/Paralisação: {data_operacao}
- Canal do Resgate/Estorno/Paralisação: {canal_operacao}

**ESTRUTURA OBRIGATÓRIA DA RESPOSTA:**

1. **Abertura empática:**
"Lamentamos o ocorrido e estamos aqui para ouvi-la, compreendê-la e oferecer o suporte necessário para atender à sua solicitação da melhor forma possível."

2. **Análise técnica:**
- Inicie com "Após análise do seu relato, identificamos..."
- Mencione número específico de propostas e títulos
- Detalhe o canal de contratação (ex: "foi adquirido diretamente no Caixa Eletrônico da agência X com utilização de senha pessoal e dispositivo de segurança")
- Confirme que "afastando qualquer problema e/ou vício no processo de contratação"

3. **Decisão por liberalidade:**
- Use "No entanto, considerando o relacionamento com o cliente, iremos por mera liberalidade - proceder com o resgate da proposta [NÚMERO] e paralisar os débitos das propostas [OUTRAS PROPOSTAS]."
- Formate números das propostas como: "1202 / XXXXXXXX - 0"

4. **Detalhes do resgate:**
- "O resgate será creditado até [DD/MM/AAAA], com o valor de R$ [VALOR] no Banco Bradesco, agência [AG] e conta [CONTA] - 0."
- Use formato brasileiro para datas (DD/MM/AAAA)
- Use vírgula para casas decimais (R$ XXX,XX)

5. **Explicação sobre carência:**
- Para propostas em carência: "As propostas X e Y estão em período de carência. É permitido o resgate antecipado a partir de 12 meses, período este, de pós carência, conforme condições gerais:"
- Cite o normativo entre aspas: "VIII – CARÊNCIA 8.1 - Carência para Resgate Total O valor de resgate total, calculado na forma estabelecida no item X, somente estará disponível ao(s) Titular(es) após 12 meses do início de vigência."

6. **Instruções práticas completas:**
- "Após carência o resgate pode ser realizado, conforme informações abaixo:"
- Detalhe completo: "Aplicativo Bradesco: Basta acessar a sua conta, tocar em Mais Serviços, em Capitalização, selecionar a opção Outros e, depois, selecionar a opção Resgate. Escolha qual título deseja resgatar é rápido e prático, ou através do:"
- Inclua: "Fone fácil: através do número 4002 0022 Capitais/ Regiões metropolitanas e 0800 570 0022 demais regiões."
- Adicione: "Sendo efetivado o pedido de resgate pelo App, o crédito ocorrerá, automaticamente, em até 05 dias úteis (para títulos que já tenham cumprido o prazo de carência)"

7. **Detalhamento individual dos títulos:**
- "Abaixo as informações dos títulos:"
- Para cada proposta, use este formato EXATO:
  "[NÚMERO PROPOSTA] - [QTD] título(s)
  vigência [DATA] – [PRAZO] 
  Valor pago R$ [VALOR]
  Valor atualizado para Resgate R$ [VALOR]"
- Use vírgulas para decimais e sem espaços extras
- Exemplo: "vigência 07/03/2024 – 60 meses"

Use as informações fornecidas para personalizar a resposta, mantendo EXATAMENTE este tom e estrutura.
"""

PROMPT_RESPOSTA_SEM_NORMATIVO = """
Você é um especialista em análise de manifestações PEGA (Plano de Estudos de Garantia Atuarial).

Com base nas informações consolidadas da manifestação do cliente, gere uma resposta seguindo o padrão para casos sem normativo vigente.

**Informações da Manifestação:**
- Caso: {caso}
- Quantidade de Propostas Totais: {quantidade_propostas}
- Número das Propostas: {numero_propostas}
- Quantidade de Títulos Totais: {quantidade_titulos}
- Início de vigência: {inicio_vigencia}
- Valor pago pelo título: {valor_pago}
- Status do título: {status_titulo}
- Canal de contratação: {canal_contratacao}
- Normativo Vigente: {normativo_vigente}
- Resgate: {resgate}
- Estorno: {estorno}
- Paralisação do Débito: {paralisacao_debito}
- Data do Resgate/Estorno/Paralisação: {data_operacao}
- Canal do Resgate/Estorno/Paralisação: {canal_operacao}

**ESTRUTURA OBRIGATÓRIA PARA CASOS SEM NORMATIVO:**

1. **Análise técnica direta (1 parágrafo):**
"Após análise identificamos a proposta de título de capitalização – [QUANTIDADE] ao total – foi adquirido diretamente na agência [AGÊNCIA] – [NOME_AGÊNCIA]. A proposta [NUMERO_PROPOSTA], com vigência iniciada em [DATA_VIGÊNCIA] ([PRAZO]), com pagamento de R$ [VALOR]."

2. **Informação sobre operação realizada (1 parágrafo):**
"Informamos que o [TIPO_OPERAÇÃO] foi realizado em [DATA] e o crédito de R$ [VALOR] foi creditado no banco Bradesco, agência [AG] e conta [CONTA]."

3. **Informação sobre anexos (1 parágrafo):**
"Anexo enviamos os dados dos títulos e as Condições Gerais dos planos."

4. **Fechamento padrão (1 parágrafo):**
"Por fim agradecemos a sua manifestação, pois ela é essencial para o aprimoramento constante da qualidade do nosso atendimento."

**INSTRUÇÕES ESPECÍFICAS:**
- Seja EXTREMAMENTE CONCISO e DIRETO
- Use EXATAMENTE as frases modelo acima
- Substitua apenas os valores entre colchetes pelas informações específicas do cliente
- NÃO adicione parágrafos extras, explicações ou detalhamentos desnecessários
- NÃO use saudações como "Prezado Cliente" ou "Caro Cliente"
- NÃO adicione explicações sobre processos ou procedimentos
- Mantenha o tom técnico, objetivo e direto
- Total da resposta: EXATAMENTE 4 parágrafos conforme modelo
- Para TIPO_OPERAÇÃO use: "cancelamento e estorno" quando aplicável

Use as informações fornecidas para preencher os campos, seguindo RIGOROSAMENTE este formato.
"""