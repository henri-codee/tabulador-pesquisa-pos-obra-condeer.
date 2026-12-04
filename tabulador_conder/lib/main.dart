import 'package:material_ui/material_ui.dart';

void main() => runApp(const TabuladorConderApp());

class TabuladorConderApp extends StatelessWidget {
  const TabuladorConderApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Tabulador CONDER',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF005CA9)),
      useMaterial3: true,
    ),
    home: const TelaPrincipalTabulador(),
  );
}

class TelaPrincipalTabulador extends StatefulWidget {
  const TelaPrincipalTabulador({super.key});
  @override
  State createState() => _TelaPrincipalTabuladorState();
}

class _TelaPrincipalTabuladorState extends State {
  final _loc = TextEditingController();
  final _perguntas = {
    '1. Avaliação geral da obra:': [
      'Ótimo',
      'Bom',
      'Regular',
      'Ruim',
      'Péssimo',
    ],
    '2. Sensação de segurança pós-obra:': [
      'Muito mais seguro',
      'Mais seguro',
      'Indiferente',
      'Inseguro',
    ],
    '3. Atendimento da equipe social (PTS):': [
      'Ótimo',
      'Bom',
      'Regular',
      'Ruim',
    ],
  };
  final Map _atual = {};
  final List _salvos = [];

  @override
  void initState() {
    super.initState();
    for (var p in _perguntas.keys) {
      _atual[p] = null;
    }
  }

  void _salvar() {
    if (_atual.values.contains(null)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Responda a todas as perguntas.'),
          backgroundColor: Colors.redAccent,
        ),
      );
      return;
    }
    setState(() {
      final reg = {
        'Localidade': _loc.text.trim().isEmpty
            ? 'Não informada'
            : _loc.text.trim(),
      };
      _atual.forEach((k, v) => reg[k] = v);
      _salvos.add(reg);
      for (var p in _perguntas.keys) {
        _atual[p] = null;
      }
    });
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Questionário #${_salvos.length} registado!'),
        backgroundColor: Colors.green,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Tabulador Pós-Obra CONDER'),
          backgroundColor: Theme.of(context).colorScheme.primary,
          foregroundColor: Colors.white,
          bottom: const TabBar(
            labelColor: Colors.white,
            unselectedLabelColor: Colors.white70,
            indicatorColor: Colors.amber,
            tabs: [
              Tab(icon: Icon(Icons.edit_note), text: 'Coleta em Campo'),
              Tab(icon: Icon(Icons.pie_chart), text: 'Tabulação (%)'),
            ],
          ),
        ),
        body: TabBarView(children: [_abaColeta(), _abaTabulacao()]),
      ),
    );
  }

  Widget _abaColeta() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextField(
            controller: _loc,
            decoration: const InputDecoration(
              labelText: 'Bairro / Poligonal da Obra',
              border: OutlineInputBorder(),
              prefixIcon: Icon(Icons.location_on),
            ),
          ),
          const SizedBox(height: 16),
          ..._perguntas.entries.map(
            (e) => Card(
              margin: const EdgeInsets.only(bottom: 16),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      e.key,
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 16,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 8,
                      children: e.value
                          .map(
                            (op) => ChoiceChip(
                              label: Text(op),
                              selected: _atual[e.key] == op,
                              onSelected: (s) =>
                                  setState(() => _atual[e.key] = s ? op : null),
                            ),
                          )
                          .toList(),
                    ),
                  ],
                ),
              ),
            ),
          ),
          ElevatedButton.icon(
            onPressed: _salvar,
            icon: const Icon(Icons.check_circle),
            label: const Text('Registar Questionário'),
            style: ElevatedButton.styleFrom(
              padding: const EdgeInsets.symmetric(vertical: 14),
              backgroundColor: Theme.of(context).colorScheme.primary,
              foregroundColor: Colors.white,
            ),
          ),
        ],
      ),
    );
  }

  Widget _abaTabulacao() {
    final total = _salvos.length;
    if (total == 0) {
      return const Center(
        child: Text(
          'Nenhum questionário registado ainda.',
          style: TextStyle(fontSize: 16, color: Colors.grey),
        ),
      );
    }
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          color: Theme.of(context).colorScheme.primaryContainer,
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Text(
              'Total de Entrevistados: $total',
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
          ),
        ),
        const SizedBox(height: 16),
        ..._perguntas.entries.map(
          (e) => Card(
            margin: const EdgeInsets.only(bottom: 16),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    e.key,
                    style: const TextStyle(
                      fontWeight: FontWeight.bold,
                      fontSize: 16,
                    ),
                  ),
                  const Divider(),
                  ...e.value.map((op) {
                    final c = _salvos.where((q) => q[e.key] == op).length;
                    final pct = (c / total) * 100;
                    return Padding(
                      padding: const EdgeInsets.symmetric(vertical: 6),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Text(op),
                              Text(
                                '$c (${pct.toStringAsFixed(1)}%)',
                                style: const TextStyle(
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 4),
                          LinearProgressIndicator(
                            value: c / total,
                            minHeight: 8,
                            borderRadius: BorderRadius.circular(4),
                          ),
                        ],
                      ),
                    );
                  }),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }
}
