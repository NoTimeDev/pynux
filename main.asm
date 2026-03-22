default rel 
bits 64 
global _start

section .data
	msg1 db "Hello, World", 10
	msg1l equ $ - msg1
	msg2 db "Supa Fun Project", 10
	msg2l equ $ - msg2 
	msg3 db "Linux is so tuff boi", 10
	msg3l equ $ - msg3 
	msg4 db "Cool ass project", 10
	msg4l equ $ - msg4

section .text 
_start:
	mov rax, 1
	mov rdi, 1
	lea rsi, [msg1]
	mov rdx, msg1l
	syscall 

	mov rax, 1
	mov rdi, 1
	lea rsi, [msg2]
	mov rdx, msg2l
	syscall 

	mov rax, 1
	mov rdi, 1
	lea rsi, [msg3]
	mov rdx, msg3l
	syscall 
	
	mov rax, 1
	mov rdi, 1
	lea rsi, [msg4]
	mov rdx, msg4l
	syscall 

	mov rax, 60 
	mov rdi, 0 
	syscall
