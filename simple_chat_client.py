import socket
from multiprocessing import Process
import struct
import time
import random
import os
import json

def processSend(client_socket, server_address, server_port, pid, groupidx):
    while True:
        time.sleep(10)
        message = {"id": pid, "message": "Hello there", "group" : groupidx}
        #print('groupidx ' + str(groupidx) + ' pid ' + str(pid))
        message = json.dumps(message)
        client_socket.sendto(message.encode(), (server_address, server_port))
        #print('Sent to server:')

def processReceive(sock):
    while True:
        print(sock.recv(10240))

if __name__ == '__main__':

    pid = os.getpid()
    groupidx = random.randint(0,1)

    server_address = '127.0.0.1'
    server_port = 10001

    # Create a UDP socket
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # Bind the socket to the port
    #MCAST_GRP = '224.1.1.1'
    #MCAST_PORT = 5007
    Multicast_ip_addresses = ['224.1.1.2','224.1.1.3']
    Multicast_ports = [5007,5007]
    IS_ALL_GROUPS = True

    # Buffer size
    buffer_size = 1024

    print("I am part of group " + str(groupidx+1))
    print("My process ID is " + str(pid))

    group_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    group_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if IS_ALL_GROUPS:
        # on this port, receives ALL multicast groups
        group_sock.bind(('', Multicast_ports[groupidx]))
    else:
        # on this port, listen ONLY to MCAST_GRP
        group_sock.bind((Multicast_ip_addresses[groupidx], Multicast_ports[groupidx]))
    mreq = struct.pack("4sl", socket.inet_aton(Multicast_ip_addresses[groupidx]), socket.INADDR_ANY)

    group_sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

    pr = Process(target=processReceive, args=(group_sock,))
    ps = Process(target=processSend, args=(client_socket,server_address,server_port,pid,groupidx,))

    pr.start()
    ps.start()
