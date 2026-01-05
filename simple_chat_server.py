import socket
import json
import struct
from multiprocessing import Process
import timeit

currentNumGrps = 0
groups = []
globalview = []
numberOfServers = 1
Multicast_ip_addresses = ['224.1.1.2','224.1.1.3']
Multicast_ports = [5007,5007]

DYNAMIC_DISCOVERY_TIMEOUT = 1


class Group:
    ip_address = '224.1.1.1'           #multicast class D ip address
    port = 5007
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    def __init__(self, ip_address, sock, port):
        MULTICAST_TTL = 2
        self.ip_address = ip_address
        self.port = port
        self.sock = sock
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, MULTICAST_TTL)

def ChatProcess(data, group):
    if data:
        group.sock.sendto(data.encode(), (group.ip_address, group.port))
        #server_socket.sendto(str.encode(message), address)
        print("Multicasted to group")

def ChangeServer(server_socket,server_address,server_port,client, group):
    #Inform new server about the client
    message = {'type' : 'ServerChange', 'client_info' : client}
    message = json.dumps(message)
    server_socket.sendto(message.encode(), (server_address,server_port))

    # Inform client about the new server
    message = {'type' : 'ServerChange', 'server_info' : (server_address,server_port)}
    message = json.dumps(message)
    group.sock.sendto(message.encode(), (group.ip_address, group.port))

def CommunicateWithClient(server_socket):
    global currentNumGrps
    global groups
    global Multicast_ip_addresses
    global Multicast_ports
    buffer_size = 1024
    while True:
        print('\nWaiting to receive message...\n')

        data, address = server_socket.recvfrom(buffer_size)
        message = json.loads(data.decode())
        print('Received message from client: ', address)
        print('Message: ', message)
        groupidx = message['group']
        if groupidx >= currentNumGrps:
            currentNumGrps = currentNumGrps + 1
            groups.append(Group(Multicast_ip_addresses[currentNumGrps - 1],socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP) ,Multicast_ports[currentNumGrps - 1]))
        ChatProcess(message['message'],groups[groupidx])

def CheckForNewServers(sock,server_group_address,server_group_port):
    buffer_size = 1024
    global globalview
    while True:
        data, address = sock.recvfrom(buffer_size)
        message = json.loads(data.decode())
        if message['type'] == 'discovery':
            send_message = {'type' : 'discoveryack'}
            send_message = json.dumps(send_message)
            sock.sendto(send_message.encode(),(server_group_address,server_group_port))
            print('Sent Discovery ACK')

if __name__ == '__main__':

    MAX_LIMIT_OF_GROUPS = 2


    server_group_address = '224.1.1.1'
    server_group_port = 5007
    isLeader = False
    IS_ALL_GROUPS = True
    buffer_size = 1024

    server_group_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    server_group_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_group_sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)

    if IS_ALL_GROUPS:
        # on this port, receives ALL multicast groups
        server_group_sock.bind(('', server_group_port))
    else:
        # on this port, listen ONLY to MCAST_GRP
        server_group_sock.bind((server_group_address, server_group_port))

    mreq = struct.pack("4sl", socket.inet_aton(server_group_address), socket.INADDR_ANY)
    server_group_sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

    # Bind the socket to the port
    server_address = ['127.0.0.1','127.0.0.1']
    server_port = [10001, 10002]

    #MCAST_GRP = '224.1.1.1'
    #MCAST_PORT = 5007

    #for i in range(2):
        #groups[i] = Group(Multicast_ip_addresses[i],socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP) ,Multicast_ports[i])

    #group_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    #group_sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, MULTICAST_TTL)

    discovery_message = {'type' : 'discovery'}
    discovery_message = json.dumps(discovery_message)
    server_group_sock.sendto(discovery_message.encode(), (server_group_address, server_group_port))
    print("Sent discovery multicast")

    #dtimeout = server_group_sock.getdefaulttimeout()
    server_group_sock.settimeout(2)

    start = timeit.default_timer()
    while True :
        try:
            data, address = server_group_sock.recvfrom(buffer_size)
            message = json.loads(data.decode())
            if message['type'] == 'discoveryack':
                numberOfServers = numberOfServers + 1
                globalview.append(address)
            if timeit.default_timer() - start > DYNAMIC_DISCOVERY_TIMEOUT:
                break
        except:
            break
    my_address_port = (server_address[numberOfServers - 1], server_port[numberOfServers - 1])
    if numberOfServers == 1:
        isLeader = True
    server_group_sock.setblocking(True)

    #server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    print(my_address_port[0], my_address_port[1])
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((my_address_port[0], my_address_port[1]))

    print('Server up and running at {}:{}'.format(my_address_port[0], my_address_port[1]))

    pserver = Process(target=CheckForNewServers, args=(server_group_sock,server_group_address,server_group_port,))
    pclient = Process(target=CommunicateWithClient, args=(server_socket,))


    pserver.start()
    pclient.start()
