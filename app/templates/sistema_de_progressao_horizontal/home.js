function confirmarRedirecionar(event, url) {
    event.preventDefault(); // Impede a navegação padrão
    if (confirm("Você deseja realmente criar a planilha inicial? Será baixada na Área de Trabalho.")) {
        window.location.href = url; // Redireciona se o usuário confirmar
    }
}