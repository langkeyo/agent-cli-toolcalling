<template>
  <div>
    <input v-model="newTodo" @keyup.enter="addTodo" placeholder="Add new task">
    <ul>
      <li v-for="(todo, index) in todos" :key="index">
        <input type="checkbox" v-model="todo.completed">
        <span :class="{ done: todo.completed }">{{ todo.text }}</span>
      </li>
    </ul>
  </div>
</template>

<script>
export default {
  data() {
    return {
      newTodo: '',
      todos: [
        { text: '完成项目', completed: false },
        { text: '写文档', completed: true }
      ]
    }
  },
  methods: {
    addTodo() {
      if (this.newTodo.trim()) {
        this.todos.push({ text: this.newTodo, completed: false })
        this.newTodo = ''
      }
    }
  }
}
</script>

<style>
.done {
  text-decoration: line-through;
  color: gray;
}
</style>