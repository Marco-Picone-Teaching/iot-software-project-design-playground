""" Creation of Paho MQTT clients """

import paho.mqtt.client as mqtt


class MqttClientFactory:
    """ Creates Paho 2.x clients using the version 2 of the callback API """

    def create(self, client_id: str) -> mqtt.Client:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
