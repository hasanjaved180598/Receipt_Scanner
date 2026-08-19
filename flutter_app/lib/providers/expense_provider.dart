import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../models/expense.dart';
import '../services/api_service.dart';

final apiServiceProvider = Provider<ApiService>((ref) => ApiService());

final expensesProvider = FutureProvider.autoDispose<List<Expense>>((ref) async {
  final api = ref.watch(apiServiceProvider);
  return api.getExpenses();
});

final categorySummaryProvider = FutureProvider.autoDispose<List<Map<String, dynamic>>>((ref) async {
  final api = ref.watch(apiServiceProvider);
  return api.getCategorySummary();
});

final monthlySummaryProvider = FutureProvider.autoDispose<List<Map<String, dynamic>>>((ref) async {
  final api = ref.watch(apiServiceProvider);
  return api.getMonthlySummary();
});

final pendingExpenseProvider = StateProvider<Expense?>((ref) => null);

final isScanningProvider = StateProvider<bool>((ref) => false);
