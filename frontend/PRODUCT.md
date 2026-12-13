# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Vue 3 + Vite, managed with pnpm (user's choice, matching the "documento maestro"). Frontend only for now: the backend (FastAPI + PostgreSQL) and the forecasting engine do not exist yet, so the app runs on demo data behind a single data module that a future API can replace.

## Users

- **Administrador / propietario** of a small restaurant in Pamplona, Norte de Santander (Colombia). Decides purchases and the menu; little experience with data tools. Mainly uses a desktop computer in the back office (primary device confirmed by the user).
- **Jefe de cocina.** Consults the day's preparation plan before cooking and records the end-of-day close (portions prepared, discarded, sold-out dishes).

## Product Purpose

Predict how many units of each dish the restaurant will sell each day and turn that prediction into a preparation plan and a shopping list, so the restaurant wastes less food, runs out of dishes less often and plans purchases with data instead of intuition. Success is measured against a baseline: % of portions not sold, sold-out dishes per day, and planning error (WAPE).

## Positioning

A forecasting tool built around a small local restaurant's real drivers of demand: day of week, Colombian holidays, Universidad de Pamplona's academic calendar (classes, exams, vacations), weather (rain, temperature) and local events. It explains each suggestion in plain words and leaves the final decision to the owner (manual adjustments with a reason).

## Operating Context

- Nightly scheduled job predicts the next 7 days per dish; monthly retraining picks the best model (seasonal naive baseline, linear/Ridge regression, decision tree / random forest, SARIMA, Prophet) by time-based validation (MAE, RMSE, WAPE).
- Suggested portions = prediction + k × typical error of the dish (k configurable per dish).
- Shopping list = predicted portions × recipe quantity per ingredient, for a 1–7 day horizon.
- Sales are uploaded as CSV/Excel exports from the point of sale.
- Project of the course Sistemas Inteligentes, Grupo B, Universidad de Pamplona (docente José Orlando Maldonado Bautista); team: Jhoan Smith Araque Jaimes, Didier José Torres Parodis, Sergio Alejandro Villamizar Espinel. Documented in the FPI-07 proposal and the "documento maestro" (análisis y diseño).

## Capabilities and Constraints

Screens defined in the documento maestro: Plan del día (home), Lista de compras, Cierre del día, Indicadores, Administración (dishes, recipes, sales upload, academic calendar, events, users). Two roles: administrador and jefe de cocina. Interface in Spanish (Colombia): decimal comma, COP currency, dates like "lunes 30 de noviembre". The restaurant is anonymized as "Restaurante X".

## Evidence on Hand

No real restaurant data yet. All numbers in the UI are demonstration data and must be visibly labeled as such. Do not invent real customers, savings, testimonials or accuracy claims.

## Product Principles

1. The prediction helps; the person decides. Every suggestion can be adjusted, with a reason.
2. Explain, don't just output: show why a number changed (holiday, rain, exams week).
3. Plain language for non-technical users; technical metrics live in Indicadores.
4. Honest uncertainty: show ranges, not false precision.
5. Waste and stock-outs are both failures; the plan balances them.

## Accessibility & Inclusion

Spanish-language UI for non-technical users; readable at a glance on desktop and usable on tablet. WCAG AA contrast; never encode status by color alone.
