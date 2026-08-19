import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import '../models/expense.dart';
import 'package:http_parser/http_parser.dart';

const String apiBaseUrl = 'http://192.168.100.12:8000';

class ApiService {
  final http.Client _client = http.Client();

  Future<Expense> scanReceipt(File imageFile) async {
    final uri = Uri.parse('$apiBaseUrl/scan');
    final request = http.MultipartRequest('POST', uri);
    request.files.add(await http.MultipartFile.fromPath(
  'file',
  imageFile.path,
  contentType: MediaType('image', 'jpeg'),
));

    final streamedResponse = await _client.send(request).timeout(const Duration(seconds: 120));
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode != 200) {
      final body = jsonDecode(response.body);
      throw Exception(body['detail'] ?? 'Failed to scan receipt');
    }

    return Expense.fromJson(jsonDecode(response.body));
  }

  Future<Expense> confirmExpense(Expense expense) async {
    final uri = Uri.parse('$apiBaseUrl/expenses');
    final response = await _client.post(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(expense.toJson()),
    );

    if (response.statusCode != 200) {
      throw Exception('Failed to save expense');
    }

    return Expense.fromJson(jsonDecode(response.body));
  }

  Future<List<Expense>> getExpenses({String? category}) async {
    final uri = Uri.parse('$apiBaseUrl/expenses').replace(
      queryParameters: category != null ? {'category': category} : null,
    );
    final response = await _client.get(uri);

    if (response.statusCode != 200) {
      throw Exception('Failed to load expenses');
    }

    final List<dynamic> data = jsonDecode(response.body);
    return data.map((json) => Expense.fromJson(json)).toList();
  }

  Future<void> updateExpense(int id, Expense expense) async {
    final uri = Uri.parse('$apiBaseUrl/expenses/$id');
    final response = await _client.put(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(expense.toJson()),
    );

    if (response.statusCode != 200) {
      throw Exception('Failed to update expense');
    }
  }

  Future<void> deleteExpense(int id) async {
    final uri = Uri.parse('$apiBaseUrl/expenses/$id');
    final response = await _client.delete(uri);

    if (response.statusCode != 200) {
      throw Exception('Failed to delete expense');
    }
  }

  Future<List<Map<String, dynamic>>> getCategorySummary() async {
    final uri = Uri.parse('$apiBaseUrl/analytics/by-category');
    final response = await _client.get(uri);

    if (response.statusCode != 200) {
      throw Exception('Failed to load category summary');
    }

    return List<Map<String, dynamic>>.from(jsonDecode(response.body));
  }

  Future<List<Map<String, dynamic>>> getMonthlySummary() async {
    final uri = Uri.parse('$apiBaseUrl/analytics/by-month');
    final response = await _client.get(uri);

    if (response.statusCode != 200) {
      throw Exception('Failed to load monthly summary');
    }

    return List<Map<String, dynamic>>.from(jsonDecode(response.body));
  }
}
