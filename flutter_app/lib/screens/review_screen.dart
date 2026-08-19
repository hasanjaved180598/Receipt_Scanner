import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../models/expense.dart';
import '../providers/expense_provider.dart';

class ReviewScreen extends ConsumerStatefulWidget {
  const ReviewScreen({super.key});

  @override
  ConsumerState<ReviewScreen> createState() => _ReviewScreenState();
}

class _ReviewScreenState extends ConsumerState<ReviewScreen> {
  late TextEditingController _vendorController;
  late TextEditingController _amountController;
  late TextEditingController _dateController;
  String _selectedCategory = 'Other';
  bool _isSaving = false;

  @override
  void initState() {
    super.initState();
    final expense = ref.read(pendingExpenseProvider);
    _vendorController = TextEditingController(text: expense?.vendor ?? '');
    _amountController = TextEditingController(text: expense?.amount.toStringAsFixed(2) ?? '0.00');
    _dateController = TextEditingController(text: expense?.date ?? '');
    _selectedCategory = expenseCategories.contains(expense?.category) ? expense!.category : 'Other';
  }

  @override
  void dispose() {
    _vendorController.dispose();
    _amountController.dispose();
    _dateController.dispose();
    super.dispose();
  }

  Future<void> _saveExpense() async {
    setState(() => _isSaving = true);

    final pending = ref.read(pendingExpenseProvider);
    final expense = Expense(
      vendor: _vendorController.text.trim().isEmpty ? 'Unknown Vendor' : _vendorController.text.trim(),
      amount: double.tryParse(_amountController.text) ?? 0.0,
      date: _dateController.text.trim(),
      category: _selectedCategory,
      rawText: pending?.rawText ?? '',
    );

    try {
      final api = ref.read(apiServiceProvider);
      await api.confirmExpense(expense);
      ref.invalidate(expensesProvider);
      ref.read(pendingExpenseProvider.notifier).state = null;

      if (mounted) {
        Navigator.popUntil(context, (route) => route.isFirst);
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Expense saved')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to save: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _isSaving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final pending = ref.watch(pendingExpenseProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Review Expense')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (pending != null && pending.amount == 0.0)
              Container(
                padding: const EdgeInsets.all(12),
                margin: const EdgeInsets.only(bottom: 16),
                decoration: BoxDecoration(
                  color: Colors.orange.shade50,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: Colors.orange.shade200),
                ),
                child: const Row(
                  children: [
                    Icon(Icons.warning_amber, color: Colors.orange),
                    SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Could not confidently read the total — please check the amount below.',
                      ),
                    ),
                  ],
                ),
              ),
            const Text('Vendor', style: TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 4),
            TextField(
              controller: _vendorController,
              decoration: const InputDecoration(border: OutlineInputBorder()),
            ),
            const SizedBox(height: 16),

            const Text('Amount', style: TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 4),
            TextField(
              controller: _amountController,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: const InputDecoration(border: OutlineInputBorder(), prefixText: '\$ '),
            ),
            const SizedBox(height: 16),

            const Text('Date', style: TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 4),
            TextField(
              controller: _dateController,
              decoration: const InputDecoration(border: OutlineInputBorder(), hintText: 'YYYY-MM-DD'),
            ),
            const SizedBox(height: 16),

            const Text('Category', style: TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 4),
            DropdownButtonFormField<String>(
              value: _selectedCategory,
              decoration: const InputDecoration(border: OutlineInputBorder()),
              items: expenseCategories
                  .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                  .toList(),
              onChanged: (value) {
                if (value != null) setState(() => _selectedCategory = value);
              },
            ),
            const SizedBox(height: 32),

            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _isSaving ? null : _saveExpense,
                style: ElevatedButton.styleFrom(padding: const EdgeInsets.symmetric(vertical: 16)),
                child: _isSaving
                    ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Text('Save Expense'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
