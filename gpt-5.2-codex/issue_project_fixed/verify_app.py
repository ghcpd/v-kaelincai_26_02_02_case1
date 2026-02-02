from src.app import create_app

app = create_app()
print('Flask app created successfully')
print('Available routes:')
for rule in app.url_map.iter_rules():
    print(f'  {list(rule.methods)} {rule.rule}')
