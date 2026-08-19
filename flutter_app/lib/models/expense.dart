class Expense {
  final int? id;
  final String vendor;
  final double amount;
  final String date;
  final String category;
  final String rawText;

  Expense({
    this.id,
    required this.vendor,
    required this.amount,
    required this.date,
    required this.category,
    this.rawText = '',
  });

  factory Expense.fromJson(Map<String, dynamic> json) {
    return Expense(
      id: json['id'] as int?,
      vendor: json['vendor'] as String,
      amount: (json['amount'] as num).toDouble(),
      date: json['date'] as String,
      category: json['category'] as String,
      rawText: json['raw_text'] as String? ?? '',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'vendor': vendor,
      'amount': amount,
      'date': date,
      'category': category,
      'raw_text': rawText,
    };
  }

  Expense copyWith({
    int? id,
    String? vendor,
    double? amount,
    String? date,
    String? category,
    String? rawText,
  }) {
    return Expense(
      id: id ?? this.id,
      vendor: vendor ?? this.vendor,
      amount: amount ?? this.amount,
      date: date ?? this.date,
      category: category ?? this.category,
      rawText: rawText ?? this.rawText,
    );
  }
}

const List<String> expenseCategories = [
  'Groceries',
  'Dining',
  'Transport',
  'Shopping',
  'Utilities',
  'Healthcare',
  'Entertainment',
  'Other',
];
