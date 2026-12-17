async def CheckAPI(model: str = None) -> typing.Literal['UP', 'DOWN']:

    Model: str | None

    if model:
        Model = model.upper()

    # Checks the actual python code file
    providerMetadataStatus = getattr(catalog_manager, Model, None).__getattribute__('Status') 

    if providerMetadataStatus.__getattribute__('LastUpdate')  > 365:
        print("Potentially depracated AI API and Model, use at own risk.")

    if (providerMetadataStatus == 'DOWN'):
        return 'DOWN'
    
    return 'UP'

async def CallAPI(config: catalog_manager.APIConfig) -> dict[str, any]:

    try:

        await UpdateRouterStatus(layer='API')

        response = requests.get(config.endpoint, headers=config.auth_header)
        data = response.json()

        if data.status_code == 200:

            await UpdateRouterStatus(layer='RESPONSE')

            encoded_content = data["content"]
            decoded_content = base64.b64decode(encoded_content).decode("utf-8")
            
            return decoded_content
    except Exception as e:
        print(e)