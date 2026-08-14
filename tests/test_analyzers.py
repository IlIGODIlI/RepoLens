from pathlib import Path
from repolens.analyzers.python_analyzer import PythonAnalyzer
from repolens.analyzers.js_ts_analyzer import JsTsAnalyzer
from repolens.analyzers.java_analyzer import JavaAnalyzer


def test_python_analyzer():
    py_code = """
import os
from datetime import datetime

class UserModel:
    def __init__(self, name: str):
        self.name = name

@app.get("/users")
def get_users():
    return calculate_users()
"""
    analyzer = PythonAnalyzer()
    res = analyzer.analyze(Path("user.py"), py_code, "user.py")

    assert res.language == "python"
    assert len(res.classes) == 1
    assert res.classes[0].name == "UserModel"
    assert len(res.functions) == 1
    assert res.functions[0].name == "get_users"
    assert len(res.api_routes) == 1
    assert res.api_routes[0].path == "/users"
    assert res.api_routes[0].http_method == "GET"


def test_js_ts_analyzer():
    js_code = """
import express from 'express';
import { authService } from './auth';

class AuthController extends BaseController {}

const loginHandler = async (req, res) => {};

app.post('/api/login', loginHandler);
"""
    analyzer = JsTsAnalyzer()
    res = analyzer.analyze(Path("app.ts"), js_code, "app.ts")

    assert res.language == "typescript"
    assert len(res.classes) == 1
    assert res.classes[0].name == "AuthController"
    assert res.classes[0].bases == ["BaseController"]
    assert len(res.functions) == 1
    assert res.functions[0].name == "loginHandler"
    assert len(res.api_routes) == 1
    assert res.api_routes[0].path == "/api/login"
    assert res.api_routes[0].http_method == "POST"


def test_java_analyzer():
    java_code = """
package com.example.service;

import java.util.List;

@RestController
public class OrderService {
    @PostMapping("/orders")
    public Order createOrder(OrderRequest req) {
        return null;
    }
}
"""
    analyzer = JavaAnalyzer()
    res = analyzer.analyze(Path("OrderService.java"), java_code, "OrderService.java")

    assert res.language == "java"
    assert len(res.classes) == 1
    assert res.classes[0].name == "OrderService"
    assert len(res.functions) == 1
    assert res.functions[0].name == "createOrder"
    assert len(res.api_routes) == 1
    assert res.api_routes[0].path == "/orders"
    assert res.api_routes[0].http_method == "POST"
