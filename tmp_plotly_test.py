import plotly
import plotly.graph_objects as go
from plotly.subplots import make_subplots
print(plotly.__version__)
fig = make_subplots(
    rows=2,
    cols=3,
    specs=[
        [{'type': 'bar'}, {'type': 'histogram'}, {'type': 'domain'}],
        [{'type': 'scatter'}, {'type': 'scatter'}, {'type': 'domain'}]
    ]
)
fig.add_trace(go.Pie(labels=['a', 'b'], values=[1, 2], hole=0.3), row=1, col=3)
fig.add_trace(go.Pie(labels=['a', 'b'], values=[1, 2], hole=0.3), row=2, col=3)
print(fig.to_dict()['data'][0].keys())
print(fig.to_dict()['data'][1].keys())
print('xaxis', fig.to_dict()['data'][0].get('xaxis'))
print('yaxis', fig.to_dict()['data'][0].get('yaxis'))
print('done')
