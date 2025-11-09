# TODO: Add Pie Chart to Dashboard

## Steps to Complete

1. **Update finance_tracker/views.py**
   - Prepare pie chart data: labels and values for categories (Income, Salaries, Expenditures, Medical, Travel, Marketing, Equipment).
   - Calculate percentages if needed, but Chart.js can handle it.
   - Pass data as JSON to template context.

2. **Modify templates/dashboard.html**
   - Add a new section for the pie chart after the stats cards.
   - Include a canvas element for the chart.
   - Add JavaScript code to initialize the pie chart with Chart.js.
   - Implement hover tooltips showing percentages.
   - Add animations, effects, and responsive design.

3. **Test Pie Chart Functionality**
   - Verify hover shows percentages correctly.
   - Check animations and visual effects.
   - Ensure chart updates when new data is added (e.g., after adding transactions/expenditures).

4. **Ensure Responsiveness**
   - Make sure the chart is mobile-friendly and adjusts to screen sizes.
