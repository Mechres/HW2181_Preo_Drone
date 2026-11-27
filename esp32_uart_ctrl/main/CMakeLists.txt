idf_component_register(SRCS "main.c" "wifi_ctrl.c"
                       REQUIRES driver esp_driver_uart esp_driver_usb_serial_jtag esp_wifi esp_netif esp_event esp_http_server nvs_flash lwip
                       EMBED_TXTFILES "index.html")
