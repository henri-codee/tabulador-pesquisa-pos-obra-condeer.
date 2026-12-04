import 'package:flutter_test/flutter_test.dart';
import 'package:tabulador_conder/main.dart';

void main() {
  testWidgets('Verifica carregamento do Tabulador CONDER', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(const TabuladorConderApp());

    expect(find.text('Tabulador Pós-Obra CONDER'), findsOneWidget);
    expect(find.text('Coleta em Campo'), findsOneWidget);
    expect(find.text('Tabulação (%)'), findsOneWidget);
  });
}
