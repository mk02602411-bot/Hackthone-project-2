import plotly.graph_objects as go
from plotly.subplots import make_subplots

fig = make_subplots(
    rows=2,
    cols=3,
    specs=[
        [{'type': 'bar'}, {'type': 'histogram'}, {'type': 'domain'}],
        [{'type': 'scatter'}, {'type': 'scatter'}, {'type': 'domain'}]
    ]
)
fig.add_trace(
    go.Bar(x=[1,2,3], y=[1,2,3]),
    row=1, col=1
)
fig.add_trace(
    go.Histogram(x=[1,2,3]),
    row=1, col=2
)
fig.add_trace(
    go.Pie(labels=['a','b'], values=[1,2], hole=0.3),
    row=1, col=3
)
fig.add_trace(
    go.Scatter(x=[1,2,3], y=[1,4,9]),
    row=2, col=1
)
fig.add_trace(
    go.Scatter(x=[1,2,3], y=[3,1,2]),
    row=2, col=2
)
fig.add_trace(
    go.Pie(labels=['x','y'], values=[3,1], hole=0.3),
    row=2, col=3
)
fig.add_vline(x=2, line_dash='dash', row=1, col=2)
fig.add_vline(x=2, line_dash='dash', row=2, col=2)
print('done')
